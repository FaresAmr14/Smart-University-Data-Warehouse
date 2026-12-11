# Data Quality & Governance

## Purpose
This folder documents the Data Quality and Data Governance responsibilities of the Smart University Data Warehouse project. It is a documentation layer for the implementation already present in the project; it does not introduce a second ETL or validation implementation.

## Scope
The project currently covers:

1. Source-data validation and quality-issue testing.
2. Incremental source ingestion into staging.
3. Dimensional transformation and loading.
4. Student history management using SCD Type 2.
5. ETL error logging and batch auditing.
6. Source-to-target data lineage.
7. Final warehouse integrity validation.

## Implementation map

| Responsibility | Current implementation | What it does |
|---|---|---|
| Generate source data | `scripts/generate_data.py` | Generates the synthetic CSV/JSON source datasets. |
| Generate quality test data | `scripts/generate_quality_issues.py` | Produces deliberately problematic test records. |
| Validate source data | `scripts/validate_data.py` | Checks the generated source datasets before loading. |
| Validate quality test data | `scripts/validate_quality_issues.py` | Checks that the intentional quality issues are present and reported as expected. |
| Incremental extraction and staging load | `scripts/etl_pipeline.py` | Reads source files, calculates row hashes, identifies new/changed/unchanged records, and appends new versions to staging. |
| Transform and load dimensions/fact | `scripts/load_dimensions_and_fact.py` | Processes completed staging batches and loads the dimensional warehouse. |
| Error-handling test | `scripts/test_pipeline_error_handling.py` | Verifies that a controlled transformation failure is rolled back and logged. |
| Error-logging test | `scripts/test_error_logging.py` | Verifies that error details are written to the SQL Server audit table. |
| Transaction/recovery test | `scripts/test_transaction_recovery.py` | Verifies rollback, retry/recovery, duplicate prevention, and audit preservation. |
| Final warehouse validation | `scripts/final_data_warehouse_validation.py` | Runs read-only checks over dimensions, facts, foreign keys, SCD2, lineage, and batch state. |

> Note: `scripts/test_error_handling.py` is also present as a test/support script. The operational pipeline remains in the two ETL scripts listed above.

## SQL Server governance objects

| Object | Responsibility |
|---|---|
| `dbo.ETL_Batch` | Records each pipeline batch, status, timestamps, and row metrics. |
| `dbo.ETL_ErrorLog` | Preserves ETL failure details for investigation and audit. |
| `dbo.Data_Lineage` | Records source-to-target traceability for processed source rows. |
| `stg.Student`, `stg.Course`, `stg.Department`, `stg.Enrollment` | Preserve raw staged source records and ingestion metadata. |
| `dw.Dim_Student` | Stores student history using SCD Type 2. |
| `dw.Dim_Course`, `dw.Dim_Department`, `dw.Dim_AcademicTerm`, `dw.Dim_Time` | Store descriptive dimensions. |
| `dw.Fact_Enrollment` | Stores enrollment facts and dimensional keys. |

## Current verified status

The final read-only validation script completed successfully with **33 checks passed and 0 failed**. The verified baseline included:

- 20 departments
- 200 courses
- 8 academic terms
- 1,089 time records
- 150,000 enrollment fact records
- 10,002 student dimension versions, including 10,001 current students

The SCD Type 2, fact integrity, foreign-key, time-key, batch-state, and lineage checks passed in that validation run.

Historical failed test batches and their error-log records are intentionally retained as audit evidence. Their presence is not treated as a validation failure.

## Design notes

- The source datasets are synthetic/generated data.
- Staging is append-only: new or changed source rows are appended with batch and source metadata.
- Incremental detection uses SHA-256 row hashes.
- `RowsUpdated` in source ingestion means a changed source row was appended as a new staging version; it does not mean the old staging row was overwritten.
- Student SCD Type 2 preserves prior versions and marks one version as current.
- Lineage is recorded at source-row-to-target mapping level. Consequently, many enrollment source rows can map to the same resolved Time or Academic Term dimension member. This does not imply duplicate dimension records.
- The final validation script is read-only and should be run after loading or recovery tests.

## Important boundary

This folder documents governance responsibilities. Do not copy the existing ETL, validation, error logging, lineage, or SCD2 code into duplicate files here. If the implementation is refactored into reusable modules later, update this documentation to point to the new canonical locations.

## Suggested execution order

1. `python scripts/validate_data.py`
2. `python scripts/etl_pipeline.py`
3. `python scripts/load_dimensions_and_fact.py`
4. `python scripts/final_data_warehouse_validation.py`

Run the test scripts only when intentionally testing the corresponding behavior. Follow each script's prompts and project README for database connection requirements. Never place database passwords in source code or documentation.
