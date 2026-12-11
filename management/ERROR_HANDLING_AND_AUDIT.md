# ETL Error Handling and Audit

## Purpose
This document describes how the project records pipeline execution and failures.

## SQL Server audit tables

### `dbo.ETL_Batch`
Tracks pipeline execution using a batch identifier, pipeline/source information, start and completion timestamps, status, and row metrics.

Expected statuses used by the workflow include `Running`, `Completed`, and `Failed`.

### `dbo.ETL_ErrorLog`
Stores error details associated with ETL failures. Historical test failures are preserved rather than deleted because they provide audit evidence.

### `dbo.Data_Lineage`
Stores source-to-target traceability, including batch, source system/file/row, target schema/table, transformation note, and recorded timestamp.

## Python implementation map

| File | Role |
|---|---|
| `scripts/etl_pipeline.py` | Creates and completes source-ingestion batch records and handles source ingestion errors. |
| `scripts/load_dimensions_and_fact.py` | Creates DW transformation batches, performs transactional transformations, and records lineage. |
| `scripts/test_error_logging.py` | Tests error-log persistence. |
| `scripts/test_pipeline_error_handling.py` | Tests controlled transformation failure, rollback, failure status, error logging, and test-data cleanup. |
| `scripts/test_transaction_recovery.py` | Tests transaction rollback and successful recovery on retry. |
| `scripts/final_data_warehouse_validation.py` | Checks batch and lineage integrity after execution. |

## Transaction behavior
The DW transformation is performed within a transaction. When a controlled failure occurs, the transaction is rolled back so partially loaded dimensional/fact data does not remain. The failed batch and error audit record are retained. A later retry can process the pending staging batch.

The tested recovery scenario confirmed:
- controlled failure was recorded;
- rollback prevented test data from leaking into the DW;
- recovery completed successfully;
- duplicate prevention passed;
- error audit history was preserved;
- temporary test data was cleaned up.

## Operational guidance
- Investigate a `Failed` batch through its batch ID and related error-log record.
- Do not delete historical failed batches or error records as routine cleanup.
- Confirm whether a staging batch remains pending before retrying.
- Run the final validation script after recovery.
- Keep credentials out of source code, logs, and documentation.
