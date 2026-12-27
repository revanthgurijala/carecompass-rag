# Databricks notebook source
from pyspark.sql import functions as F

account = "stcarecompass"
silver = f"abfss://silver@{account}.dfs.core.windows.net/ehr"
silver_q = f"abfss://silver@{account}.dfs.core.windows.net/_quarantine"
gold = f"abfss://gold@{account}.dfs.core.windows.net/carecompass"

def read_silver(name):
    return spark.read.format("delta").load(f"{silver}/{name}")

def write_delta(df, path, label):
    # overwrite = safe to re-run; overwriteSchema lets you change columns later
    (df.write.format("delta").mode("overwrite")
       .option("overwriteSchema", "true").save(path))
    print(f"{label}: {df.count()} rows saved")

# COMMAND ----------

dim_patient = read_silver("patients").select(
    "patient_id", "full_name", "gender", "birth_date", "city", "insurance_plan")
dim_provider = read_silver("providers").select(
    "provider_id", "provider_name", "department")

# A calendar table: one row per day, with handy labels for dashboards
dim_date = (spark.sql("""
        SELECT explode(sequence(to_date('2024-01-01'), to_date('2026-12-31'),
                                interval 1 day)) AS date""")
    .withColumn("year", F.year("date"))
    .withColumn("quarter", F.quarter("date"))
    .withColumn("month", F.month("date"))
    .withColumn("month_name", F.date_format("date", "MMMM"))
    .withColumn("year_month", F.date_format("date", "yyyy-MM"))
    .withColumn("day_name", F.date_format("date", "EEEE")))

write_delta(dim_patient, f"{gold}/dim_patient", "dim_patient")        # 1000
write_delta(dim_provider, f"{gold}/dim_provider", "dim_provider")     # 40
write_delta(dim_date, f"{gold}/dim_date", "dim_date")                 # 1096

# COMMAND ----------

enc = read_silver("encounters")
pat = read_silver("patients").select("patient_id", "birth_date")
bill = read_silver("billing").select(
    "encounter_id",
    F.col("amount_inr").alias("bill_amount_inr"),
    F.col("status").alias("bill_status"))
lab_counts = (read_silver("lab_results")
    .groupBy("encounter_id").agg(F.count("*").alias("lab_count")))
rx_counts = (read_silver("prescriptions")
    .groupBy("encounter_id").agg(F.count("*").alias("rx_count")))

fact = (enc
    .join(pat, "patient_id", "left")
    .join(bill, "encounter_id", "left")
    .join(lab_counts, "encounter_id", "left")
    .join(rx_counts, "encounter_id", "left")
    .withColumn("lab_count", F.coalesce("lab_count", F.lit(0)))   # no labs = 0
    .withColumn("rx_count", F.coalesce("rx_count", F.lit(0)))
    .withColumn("age_at_admit",
                F.floor(F.months_between("admit_date", "birth_date") / 12).cast("int")))
print("joined rows:", fact.count())     # should still be 5000

# COMMAND ----------

# Rule: a patient cannot be admitted before they were born.
before_birth = (fact.filter(F.col("admit_date") < F.col("birth_date"))
                    .withColumn("reject_reason", F.lit("admitted before birth date")))
good = fact.filter(F.col("admit_date") >= F.col("birth_date"))

fact_encounter = (good
    .withColumn("age_group",
        F.when(F.col("age_at_admit") < 18, "0-17")
         .when(F.col("age_at_admit") < 40, "18-39")
         .when(F.col("age_at_admit") < 65, "40-64")
         .otherwise("65+"))
    .select("encounter_id", "patient_id", "provider_id", "admit_date", "discharge_date",
            "visit_type", "diagnosis", "length_of_stay_days", "age_at_admit", "age_group",
            "bill_amount_inr", "bill_status", "lab_count", "rx_count"))

write_delta(fact_encounter, f"{gold}/fact_encounter", "fact_encounter")
write_delta(before_birth, f"{silver_q}/encounters_before_birth", "quarantined visits")

# COMMAND ----------

fact_encounter = spark.read.format("delta").load(f"{gold}/fact_encounter")
dim_provider = spark.read.format("delta").load(f"{gold}/dim_provider")

summary = (fact_encounter
    .join(dim_provider, "provider_id")
    .withColumn("year_month", F.date_format("admit_date", "yyyy-MM"))
    .groupBy("year_month", "department")
    .agg(F.count("*").alias("visits"),
         F.round(F.avg("length_of_stay_days"), 2).alias("avg_length_of_stay"),
         F.sum("bill_amount_inr").alias("total_billed_inr"),
         F.sum(F.when(F.col("bill_status") == "Denied", 1).otherwise(0)).alias("denied_bills"),
         F.sum("lab_count").alias("labs_ordered"))
    .orderBy("year_month", "department"))

write_delta(summary, f"{gold}/monthly_department_summary", "monthly_department_summary")
display(summary.limit(10))

# COMMAND ----------

f = spark.read.format("delta").load(f"{gold}/fact_encounter")
q = spark.read.format("delta").load(f"{silver_q}/encounters_before_birth")

print("fact + quarantined:", f.count() + q.count())                     # 5000
print("duplicate encounter_ids in fact:",
      f.count() - f.select("encounter_id").distinct().count())          # 0

silver_total = read_silver("billing").agg(F.sum("amount_inr")).first()[0]
fact_total = f.agg(F.sum("bill_amount_inr")).first()[0]
q_total = q.agg(F.sum("bill_amount_inr")).first()[0] or 0
print("billing adds up:", silver_total == fact_total + q_total)         # True

# COMMAND ----------

display(summary.groupBy("department")
    .agg(F.sum("visits").alias("visits"), F.sum("denied_bills").alias("denied_bills"),
         F.sum("total_billed_inr").alias("billed_inr"))
    .orderBy(F.desc("denied_bills")))