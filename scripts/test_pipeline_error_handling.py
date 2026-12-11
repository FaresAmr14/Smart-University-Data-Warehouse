import pyodbc
import getpass
import hashlib
import sys
import load_dimensions_and_fact as etl

SERVER = "10.211.55.3,1433"
DATABASE = "SmartUniversityDW"
DRIVER = "ODBC Driver 18 for SQL Server"

SOURCE_PIPELINE = "Smart University ETL Pipeline"
DW_PIPELINE = "DW_Transformation_Load"
SOURCE_SYSTEM = "CSV_JSON_Files"

TEST_DEPARTMENT_ID = "DPT_ETL_ERROR_TEST_20261211"
TEST_SOURCE_FILE = "test_error_handling.csv"

password = getpass.getpass("Enter SQL Server password: ")

CONNECTION_STRING = (
    f"DRIVER={{{DRIVER}}};"
    f"SERVER={SERVER};"
    f"DATABASE={DATABASE};"
    "UID=sa;"
    f"PWD={password};"
    "Encrypt=yes;"
    "TrustServerCertificate=yes;"
    "Connection Timeout=10;"
)


def get_connection():
    return pyodbc.connect(CONNECTION_STRING)


def create_test_staging_batch():
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            INSERT INTO dbo.ETL_Batch
            (
                PipelineName, SourceSystem, StartedAt,
                CompletedAt, BatchStatus, RowsRead,
                RowsInserted, RowsUpdated, RowsRejected
            )
            OUTPUT INSERTED.BatchID
            VALUES (?, ?, SYSDATETIME(), SYSDATETIME(),
                    'Completed', 1, 1, 0, 0);
        """, SOURCE_PIPELINE, SOURCE_SYSTEM)

        source_batch_id = cursor.fetchone()[0]

        test_hash = hashlib.sha256(
            TEST_DEPARTMENT_ID.encode("utf-8")
        ).digest()

        cursor.execute("""
            INSERT INTO stg.Department
            (
                SourceDepartmentID,
                DepartmentName,
                FacultyName,
                SourceSystem,
                SourceFile,
                SourceRowID,
                BatchID,
                LoadedAt,
                RowHash
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, SYSDATETIME(), ?);
        """,
            TEST_DEPARTMENT_ID,
            "ETL Error Test Department",
            "ETL Testing Faculty",
            SOURCE_SYSTEM,
            TEST_SOURCE_FILE,
            "ERROR_TEST_ROW_001",
            source_batch_id,
            test_hash
        )

        connection.commit()

        print("\nTEST STAGING DATA CREATED")
        print("Source Batch ID:", source_batch_id)

        return source_batch_id

    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def force_failure(cursor, *args, **kwargs):
    raise RuntimeError(
        "TEST: Simulated failure inside load_departments."
    )


def verify_test_result(previous_batch_id, source_batch_id):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT TOP 1
                BatchID, BatchStatus, RowsRead,
                RowsInserted, RowsUpdated, RowsRejected
            FROM dbo.ETL_Batch
            WHERE BatchID > ?
              AND PipelineName = ?
              AND SourceSystem = ?
            ORDER BY BatchID DESC;
        """,
            previous_batch_id,
            DW_PIPELINE,
            f"Staging_Batch_{source_batch_id}"
        )

        batch = cursor.fetchone()

        if not batch:
            print("\nTEST FAILED: No new DW batch was created.")
            return False

        dw_batch_id = batch[0]

        cursor.execute("""
            SELECT COUNT(*)
            FROM dbo.ETL_ErrorLog
            WHERE BatchID = ?
              AND ErrorCode = 'TRANSFORMATION_FAILED'
              AND ErrorMessage LIKE '%TEST: Simulated failure%';
        """, dw_batch_id)

        error_count = cursor.fetchone()[0]

        cursor.execute("""
            SELECT COUNT(*)
            FROM dw.Dim_Department
            WHERE DepartmentID = ?;
        """, TEST_DEPARTMENT_ID)

        leaked_rows = cursor.fetchone()[0]

        print("\n" + "=" * 55)
        print("PIPELINE ERROR HANDLING TEST RESULTS")
        print("=" * 55)
        print("Source Batch ID:", source_batch_id)
        print("DW Batch ID:", dw_batch_id)
        print("Batch Status:", batch[1])
        print("Rows Read:", batch[2])
        print("Rows Inserted:", batch[3])
        print("Rows Updated:", batch[4])
        print("Rows Rejected:", batch[5])
        print("Logged Errors:", error_count)
        print("Test Rows Leaked into DW:", leaked_rows)

        passed = (
            batch[1] == "Failed"
            and error_count == 1
            and leaked_rows == 0
        )

        if passed:
            print("\nREAL PIPELINE ERROR HANDLING TEST PASSED")
        else:
            print("\nREAL PIPELINE ERROR HANDLING TEST FAILED")

        return passed

    finally:
        connection.close()


def cleanup_test_staging(source_batch_id):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            DELETE FROM stg.Department
            WHERE BatchID = ?
              AND SourceDepartmentID = ?;
        """, source_batch_id, TEST_DEPARTMENT_ID)

        connection.commit()
        print("\nTest staging record cleaned up.")
        print("ETL batch and error log records were preserved.")

    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def main():
    print("\nSTARTING PIPELINE ERROR HANDLING TEST")
    print("=" * 65)

    etl.get_connection = get_connection

    connection = get_connection()
    cursor = connection.cursor()

    try:
        pending = etl.get_pending_staging_batches(cursor)

        cursor.execute("""
            SELECT ISNULL(MAX(BatchID), 0)
            FROM dbo.ETL_Batch
        """)

        previous_batch_id = cursor.fetchone()[0]

    finally:
        connection.close()

    if pending:
        print("\\nTEST ABORTED: Existing pending batches were found.")
        print(pending)
        return

    source_batch_id = create_test_staging_batch()

    etl.load_departments = force_failure

    print("\nRUNNING PIPELINE WITH CONTROLLED FAILURE")

    etl.main()

    passed = verify_test_result(
        previous_batch_id,
        source_batch_id
    )

    if passed:
        cleanup_test_staging(source_batch_id)
    else:
        print("\nTest staging data was preserved for investigation.")
        sys.exit(1)


if __name__ == "__main__":
    main()
