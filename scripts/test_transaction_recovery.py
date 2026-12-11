import getpass
import hashlib
import pyodbc
from datetime import datetime

import sys
from pathlib import Path

# Add project root to Python path
PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts import load_dimensions_and_fact as etl

# ============================================================
# CONFIGURATION
# ============================================================

SERVER = "10.211.55.3,1433"
DATABASE = "SmartUniversityDW"
DRIVER = "ODBC Driver 18 for SQL Server"

SOURCE_PIPELINE = "Smart University ETL Pipeline"
DW_PIPELINE = "DW_Transformation_Load"
SOURCE_SYSTEM = "CSV_JSON_Files"

TEST_ID = "DPT_TXN_RECOVERY_20261211"
TEST_NAME = "Transaction Recovery Test Department"
TEST_FACULTY = "Transaction Recovery Test Faculty"

# ============================================================
# CONNECTION
# ============================================================

def connect():
    password = getpass.getpass("Enter SQL Server password: ")

    connection_string = (
        f"DRIVER={{{DRIVER}}};"
        f"SERVER={SERVER};"
        f"DATABASE={DATABASE};"
        "UID=sa;"
        f"PWD={password};"
        "Encrypt=yes;"
        "TrustServerCertificate=yes;"
        "Connection Timeout=10;"
    )

    return pyodbc.connect(connection_string)


# ============================================================
# ASSERTION
# ============================================================

def check(condition, message):
    if not condition:
        raise AssertionError(message)

    print(f"[PASS] {message}")


# ============================================================
# CREATE CONTROLLED STAGING BATCH
# ============================================================

def create_test_batch(connection):
    cursor = connection.cursor()
    now = datetime.now()

    cursor.execute(
        """
        INSERT INTO dbo.ETL_Batch
        (
            PipelineName,
            SourceSystem,
            StartedAt,
            CompletedAt,
            BatchStatus,
            RowsRead,
            RowsInserted,
            RowsUpdated,
            RowsRejected,
            RowsSkipped
        )
        OUTPUT INSERTED.BatchID
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        SOURCE_PIPELINE,
        SOURCE_SYSTEM,
        now,
        now,
        "Completed",
        1,
        1,
        0,
        0,
        0
    )

    source_batch_id = cursor.fetchone()[0]

    row_hash = hashlib.sha256(
        f"{TEST_ID}|{TEST_NAME}|{TEST_FACULTY}".encode("utf-8")
    ).digest()

    cursor.execute(
        """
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
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        TEST_ID,
        TEST_NAME,
        TEST_FACULTY,
        SOURCE_SYSTEM,
        "transaction_recovery_test.json",
        "TRANSACTION_TEST_ROW_001",
        source_batch_id,
        now,
        row_hash
    )

    connection.commit()
    cursor.close()

    print(f"Source Batch ID: {source_batch_id}")

    return source_batch_id


# ============================================================
# DATABASE CHECKS
# ============================================================

def get_department_count(connection):
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM dw.Dim_Department
        WHERE DepartmentID = ?
        """,
        TEST_ID
    )

    result = cursor.fetchone()[0]
    cursor.close()

    return result


def get_dw_batch(connection, source_batch_id):
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT TOP 1
            BatchID,
            BatchStatus,
            RowsRead,
            RowsInserted,
            RowsUpdated,
            RowsRejected
        FROM dbo.ETL_Batch
        WHERE PipelineName = ?
          AND SourceSystem = ?
        ORDER BY BatchID DESC
        """,
        DW_PIPELINE,
        f"Staging_Batch_{source_batch_id}"
    )

    result = cursor.fetchone()
    cursor.close()

    return result


def get_error_count(connection, dw_batch_id):
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM dbo.ETL_ErrorLog
        WHERE BatchID = ?
        """,
        dw_batch_id
    )

    result = cursor.fetchone()[0]
    cursor.close()

    return result


# ============================================================
# CONTROLLED FAILURE
# ============================================================

def run_failure_attempt(source_batch_id):
    print("\n" + "=" * 65)
    print("PHASE 1: CONTROLLED FAILURE")
    print("=" * 65)

    original_load_courses = etl.load_courses

    def force_failure(*args, **kwargs):
        raise RuntimeError(
            "TEST: Controlled failure after Department loading."
        )

    try:
        # Department loading runs before Course loading.
        etl.load_courses = force_failure
        etl.main()

    finally:
        # Restore the real function even if the test fails.
        etl.load_courses = original_load_courses


# ============================================================
# RECOVERY ATTEMPT
# ============================================================

def run_recovery_attempt():
    print("\n" + "=" * 65)
    print("PHASE 2: RECOVERY")
    print("=" * 65)

    # The real loader is restored.
    # The failed staging batch should be picked up again.
    etl.main()


# ============================================================
# CLEANUP TEST DATA
# ============================================================

def cleanup_test_data(connection, source_batch_id):
    cursor = connection.cursor()

    # Remove only the test dimension record.
    cursor.execute(
        """
        DELETE FROM dw.Dim_Department
        WHERE DepartmentID = ?
        """,
        TEST_ID
    )

    # Remove only the test staging record.
    cursor.execute(
        """
        DELETE FROM stg.Department
        WHERE SourceDepartmentID = ?
          AND BatchID = ?
        """,
        TEST_ID,
        source_batch_id
    )

    connection.commit()
    cursor.close()

    print("\nTest data cleaned successfully.")
    print("ETL batch and error-log audit records were preserved.")


# ============================================================
# MAIN TEST
# ============================================================

def main():
    connection = connect()
    source_batch_id = None

    try:
        print("\n")
        print("=" * 65)
        print("SMART UNIVERSITY DATA WAREHOUSE")
        print("TRANSACTION INTEGRITY & RECOVERY TEST")
        print("=" * 65)

        # ----------------------------------------------------
        # 1. Ensure no old test record exists.
        # ----------------------------------------------------

        check(
            get_department_count(connection) == 0,
            "No previous test department exists."
        )

        # ----------------------------------------------------
        # 2. Create controlled source batch.
        # ----------------------------------------------------

        source_batch_id = create_test_batch(connection)

        # ----------------------------------------------------
        # 3. Run pipeline with controlled failure.
        # ----------------------------------------------------

        run_failure_attempt(source_batch_id)

        failed_batch = get_dw_batch(connection, source_batch_id)

        check(
            failed_batch is not None,
            "DW batch was created during the first attempt."
        )

        dw_batch_id = failed_batch[0]

        check(
            failed_batch[1] == "Failed",
            "First attempt was marked as Failed."
        )

        check(
            get_department_count(connection) == 0,
            "Department insert was rolled back."
        )

        check(
            get_error_count(connection, dw_batch_id) >= 1,
            "Controlled failure was recorded in ETL_ErrorLog."
        )

        print("\nFirst attempt successfully rolled back.")

        # ----------------------------------------------------
        # 4. Retry the same staging batch.
        # ----------------------------------------------------

        run_recovery_attempt()

        recovered_batch = get_dw_batch(
            connection,
            source_batch_id
        )

        check(
            recovered_batch is not None,
            "Recovery DW batch exists."
        )

        check(
            recovered_batch[1] == "Completed",
            "Recovery attempt completed successfully."
        )

        check(
            get_department_count(connection) == 1,
            "Department was inserted exactly once."
        )

        # ----------------------------------------------------
        # 5. Verify no duplicate dimension records.
        # ----------------------------------------------------

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT COUNT(*)
            FROM dw.Dim_Department
            WHERE DepartmentID = ?
            """,
            TEST_ID
        )

        duplicate_check = cursor.fetchone()[0]
        cursor.close()

        check(
            duplicate_check == 1,
            "No duplicate Department dimension records exist."
        )

        # ----------------------------------------------------
        # 6. Preserve error history.
        # ----------------------------------------------------

        check(
            get_error_count(connection, dw_batch_id) >= 1,
            "Original failed attempt remains in the error log."
        )

        print("\n" + "=" * 65)
        print("TRANSACTION INTEGRITY & RECOVERY TEST PASSED")
        print("=" * 65)

        print(f"Source Batch ID: {source_batch_id}")
        print(f"Failed DW Batch ID: {dw_batch_id}")
        print(f"Recovery DW Batch ID: {recovered_batch[0]}")
        print(f"Recovery Status: {recovered_batch[1]}")
        print(f"Department Records: {duplicate_check}")
        print("Rollback: PASSED")
        print("Recovery: PASSED")
        print("Duplicate Prevention: PASSED")
        print("Error Audit Preservation: PASSED")

        # ----------------------------------------------------
        # 7. Cleanup only after all assertions pass.
        # ----------------------------------------------------

        cleanup_test_data(connection, source_batch_id)

    except Exception as error:
        connection.rollback()

        print("\n" + "=" * 65)
        print("TRANSACTION RECOVERY TEST FAILED")
        print("=" * 65)
        print(f"Error: {error}")

        print(
            "\nTest records were not automatically removed "
            "if the recovery did not complete."
        )

        raise

    finally:
        connection.close()


if __name__ == "__main__":
    main()
