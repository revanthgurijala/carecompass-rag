# carecompass-rag

## Build log

- Storage: ADLS Gen2 account (hierarchical namespace ON), LRS, Central India
- Containers: landing -> bronze -> silver -> gold, plus docs
- Data: 6 synthetic EHR CSVs in landing/ehr; 5 fictional policy documents in docs/policies

- ADF: adf-carecompass (V2), managed identity with Storage Blob Data Contributor on the lake
- Pipeline pl_ehr_landing_to_bronze: Copy activity, binary copy landing/ehr -> bronze/ehr, tested idempotent (re-run gives same 6 files)

- Databricks security: access connector (managed identity) -> storage credential -> external locations on bronze/silver/gold/docs. No keys or passwords used.

- Databricks: Azure Databricks Premium workspace, serverless compute for notebooks (no cluster to manage)

/subscriptions/5c09b7fd-c397-4e00-b852-8784a00760ff/resourceGroups/rg-carecompass-dev/providers/Microsoft.Databricks/accessConnectors/ac-carecompass

- Silver: PySpark cleans bronze CSVs into Delta tables (dedupe by key, standardise gender, fill missing city, cast types, quarantine bad lab rows). Re-run safe (overwrite).
- Quality checks: no orphan encounters or labs, no negative stays, quarantine folder holds 40 rejected lab rows

- Gold: star schema in Delta (dim_patient, dim_provider, dim_date, fact_encounter at one row per visit) plus monthly_department_summary
- Rule: visits before birth date are quarantined; billing reconciles silver = gold + quarantine

