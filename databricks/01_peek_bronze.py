# Databricks notebook source
account = "stcarecompass"
bronze = f"abfss://bronze@{account}.dfs.core.windows.net/ehr"
display(dbutils.fs.ls(bronze))

# COMMAND ----------

patients = spark.read.option("header", True).csv(f"{bronze}/patients.csv")
patients.printSchema()
display(patients.limit(10))
print("rows:", patients.count())

# COMMAND ----------

from pyspark.sql import functions as F

print("exact duplicate rows:", patients.count() - patients.dropDuplicates().count())
print("missing city:", patients.filter(F.col("city").isNull() | (F.trim("city") == "")).count())
patients.groupBy("gender").count().show()