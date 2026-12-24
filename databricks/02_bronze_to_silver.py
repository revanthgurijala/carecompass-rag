# Databricks notebook source
from pyspark.sql import functions as F

account = "stcarecompass"
bronze = f"abfss://bronze@{account}.dfs.core.windows.net/ehr"
silver = f"abfss://silver@{account}.dfs.core.windows.net/ehr"
quarantine = f"abfss://silver@{account}.dfs.core.windows.net/_quarantine"

def read_bronze(name):
    # CSV files have no types, so everything arrives as text
    return spark.read.option("header", True).csv(f"{bronze}/{name}.csv")

def write_delta(df, path, label):
    # "overwrite" = replace the old version, so running twice gives the same result
    df.write.format("delta").mode("overwrite").save(path)
    print(f"{label}: {df.count()} rows saved")

# COMMAND ----------

raw = read_bronze("patients")
print("bronze patients:", raw.count())            # 1010

patients = (raw
    .dropDuplicates(["patient_id"])                # one row per patient
    .withColumn("full_name", F.trim("full_name"))
    .withColumn("gender", F.upper(F.trim("gender")))          # m -> M, f -> F
    .withColumn("city", F.when(F.trim(F.coalesce("city", F.lit(""))) == "", "Unknown")
                         .otherwise(F.trim("city")))          # blank -> Unknown
    .withColumn("birth_date", F.to_date("birth_date"))        # text -> real date
    .withColumn("ingested_at", F.current_timestamp())         # when we cleaned it
)

write_delta(patients, f"{silver}/patients", "silver patients")   # 1000
patients.groupBy("gender").count().show()                        # only M and F now

# COMMAND ----------

providers = (read_bronze("providers")
    .dropDuplicates(["provider_id"])
    .withColumn("provider_name", F.trim("provider_name"))
    .withColumn("department", F.trim("department"))
    .withColumn("ingested_at", F.current_timestamp()))
write_delta(providers, f"{silver}/providers", "silver providers")      # 40

encounters = (read_bronze("encounters")
    .dropDuplicates(["encounter_id"])
    .withColumn("admit_date", F.to_date("admit_date"))
    .withColumn("discharge_date", F.to_date("discharge_date"))
    .withColumn("length_of_stay_days", F.datediff("discharge_date", "admit_date"))
    .withColumn("ingested_at", F.current_timestamp()))
write_delta(encounters, f"{silver}/encounters", "silver encounters")  # 5000
print("negative stays:", encounters.filter("length_of_stay_days < 0").count())   # 0

# COMMAND ----------

labs = (read_bronze("lab_results")
    .dropDuplicates(["lab_id"])
    .withColumn("result_value", F.col("result_value").cast("double"))   # text -> number
    .withColumn("result_date", F.to_date("result_date"))
    .withColumn("ingested_at", F.current_timestamp()))

good = labs.filter(F.col("result_value").isNotNull())
bad = (labs.filter(F.col("result_value").isNull())
           .withColumn("reject_reason", F.lit("missing result_value")))

write_delta(good, f"{silver}/lab_results", "silver lab_results")           # 7960
write_delta(bad, f"{quarantine}/lab_results", "quarantined lab rows")      # 40

# COMMAND ----------

prescriptions = (read_bronze("prescriptions")
    .dropDuplicates(["rx_id"])
    .withColumn("days_supply", F.col("days_supply").cast("int"))
    .withColumn("ingested_at", F.current_timestamp()))
write_delta(prescriptions, f"{silver}/prescriptions", "silver prescriptions")   # 6000

billing = (read_bronze("billing")
    .dropDuplicates(["bill_id"])
    .withColumn("amount_inr", F.col("amount_inr").cast("int"))
    .withColumn("status", F.trim("status"))
    .withColumn("ingested_at", F.current_timestamp()))
write_delta(billing, f"{silver}/billing", "silver billing")                     # 5000

# COMMAND ----------

p = spark.read.format("delta").load(f"{silver}/patients")
e = spark.read.format("delta").load(f"{silver}/encounters")
l = spark.read.format("delta").load(f"{silver}/lab_results")

print("patients with bad gender:", p.filter(~F.col("gender").isin("M", "F")).count())      # 0
print("patients still without city:", p.filter(F.col("city") == "").count())               # 0
print("encounters with unknown patient:", e.join(p, "patient_id", "left_anti").count())    # 0
print("labs with unknown encounter:", l.join(e, "encounter_id", "left_anti").count())      # 0