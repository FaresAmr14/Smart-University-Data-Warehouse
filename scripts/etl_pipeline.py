
import sys
from pathlib import Path

# Ensure project root is available when running directly.
BASE_DIR = Path(__file__).resolve().parent.parent

if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))


# ============================================================
# SHARED CONFIGURATION
# ============================================================

from etl.common.config import (
    DATA_DIR,
    SERVER,
    DATABASE,
    DRIVER,
    SOURCE_SYSTEM,
    SOURCE_PIPELINE,
    BATCH_SIZE,
)

PIPELINE_NAME = SOURCE_PIPELINE


# ============================================================
# SOURCE MODULES
# ============================================================

from etl.common.connection import get_connection

from etl.common.logging_config import (
    get_logger,
    log_pipeline_start,
    log_pipeline_success,
    log_pipeline_failure,
)

from etl.source.sources_config import SOURCES
from etl.source.reader import read_source_file
from etl.source.hashing import generate_row_hash

from etl.source.incremental import (
    get_latest_hashes,
    classify_records,
)

from etl.source.staging_loader import (
    build_insert_sql,
    prepare_staging_values,
    insert_staging_records,
)

from etl.source.batch_manager import (
    create_etl_batch,
    complete_etl_batch,
    log_etl_error,
    fail_etl_batch,
)


# ============================================================
# SOURCE ETL PROCESSING
# ============================================================

def load_source(cursor, source, batch_id):

    table_name = source["table"]

    print("\n" + "=" * 60)
    print(f"PROCESSING: {table_name}")
    print("=" * 60)

    records = read_source_file(source)
    rows_read = len(records)

    previous_hashes = get_latest_hashes(
        cursor,
        source
    )

    (
        new_records,
        changed_records,
        rows_skipped
    ) = classify_records(
        records,
        source,
        previous_hashes
    )

    insert_sql = build_insert_sql(source)

    values = prepare_staging_values(
        source,
        batch_id,
        new_records,
        changed_records
    )

    inserted_physical_rows = insert_staging_records(
        cursor,
        insert_sql,
        values
    )

    rows_inserted = len(new_records)
    rows_updated = len(changed_records)

    print(f"Rows Read:              {rows_read}")
    print(f"New Records:            {rows_inserted}")
    print(f"Changed Records:        {rows_updated}")
    print(f"Unchanged Records:      {rows_skipped}")
    print(f"Physical Rows Inserted: {inserted_physical_rows}")

    return {
        "rows_read": rows_read,
        "rows_inserted": rows_inserted,
        "rows_updated": rows_updated,
        "rows_skipped": rows_skipped,
    }


# ============================================================
# MAIN PIPELINE
# ============================================================

def main():

    connection = None
    cursor = None
    batch_id = None

    logger = get_logger(PIPELINE_NAME)

    print("\n")
    print("=" * 60)
    print("SMART UNIVERSITY DATA WAREHOUSE")
    print("INCREMENTAL SOURCE ETL PIPELINE")
    print("=" * 60)

    try:

        logger.info("Connecting to SQL Server.")

        connection = get_connection()
        cursor = connection.cursor()

        print("\nSQL Server connection successful.")
        logger.info("SQL Server connection successful.")

        # Create new source ETL batch.
        batch_id = create_etl_batch(cursor)

        print(f"\nNew Batch ID: {batch_id}")

        log_pipeline_start(
            logger,
            PIPELINE_NAME,
            batch_id
        )

        totals = {
            "rows_read": 0,
            "rows_inserted": 0,
            "rows_updated": 0,
            "rows_skipped": 0,
        }

        # Process all source files.
        for source in SOURCES:

            logger.info(
                "Processing source table: %s | BatchID=%s",
                source["table"],
                batch_id
            )

            result = load_source(
                cursor,
                source,
                batch_id
            )

            for key in totals:
                totals[key] += result[key]

            logger.info(
                "Source completed: %s | Read=%s | Inserted=%s "
                "| Updated=%s | Skipped=%s",
                source["table"],
                result["rows_read"],
                result["rows_inserted"],
                result["rows_updated"],
                result["rows_skipped"]
            )

        # Complete source ETL batch.
        complete_etl_batch(
            cursor,
            batch_id,
            totals
        )

        log_pipeline_success(
            logger,
            PIPELINE_NAME,
            batch_id
        )

        # Final report.
        print("\n")
        print("=" * 60)
        print("INCREMENTAL ETL PIPELINE COMPLETED")
        print("=" * 60)

        print(f"Batch ID:          {batch_id}")
        print(f"Rows Read:         {totals['rows_read']}")
        print(f"Rows Inserted:     {totals['rows_inserted']}")
        print(f"Rows Updated:      {totals['rows_updated']}")
        print(f"Rows Skipped:      {totals['rows_skipped']}")
        print("Rows Rejected:     0")
        print("Batch Status:      Completed")

        print("=" * 60)

    except Exception as error:

        print("\n")
        print("=" * 60)
        print("INCREMENTAL ETL PIPELINE FAILED")
        print("=" * 60)

        print("Error:", error)

        log_pipeline_failure(
            logger,
            PIPELINE_NAME,
            error,
            batch_id
        )

        if cursor is not None and batch_id is not None:

            fail_etl_batch(
                cursor,
                batch_id,
                error
            )

            print(f"Failed Batch ID: {batch_id}")

        raise

    finally:

        if cursor is not None:
            cursor.close()

        if connection is not None:
            connection.close()


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":
    main()
