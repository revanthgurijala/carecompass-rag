# carecompass-rag

## Build log
- Storage: ADLS Gen2 account (hierarchical namespace ON), LRS, Central India
- Containers: landing -> bronze -> silver -> gold, plus docs
- Data: 6 synthetic EHR CSVs in landing/ehr; 5 fictional policy documents in docs/policies

- ADF: adf-carecompass (V2), managed identity with Storage Blob Data Contributor on the lake
- Pipeline pl_ehr_landing_to_bronze: Copy activity, binary copy landing/ehr -> bronze/ehr, tested idempotent (re-run gives same 6 files)