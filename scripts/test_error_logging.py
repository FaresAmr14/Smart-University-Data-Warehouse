import getpass
import uuid
import pyodbc

SERVER = "10.211.55.3,1433"
DATABASE = "SmartUniversityDW"
DRIVER = "ODBC Driver 18 for SQL Server"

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

connection = None
cursor = None
test_passed = False

test_source_row_id = f"PYTHON_TEST_{uuid.uuid4().hex}"
test_error_message = "Python transactional error logging test."

try:
    connection = pyodbc.connect(connection_string)
    cursor = connection.cursor()

    print("=" * 60)
    print("STARTING SAFE ERROR LOGGING TEST")
    print("=" * 60)

    cursor.execute("""
        SELECT TOP 1 BatchID
        FROM dbo.ETL_Batch
        ORDER BY BatchID DESC;
    """)

    batch_row = cursor.fetchone()

    if batch_row is None:
        raise RuntimeError("No ETL batch exists.")

    batch_id = batch_row[0]

    cursor.execute("""
        INSERT INTO dbo.ETL_ErrorLog
        (
            BatchID, SourceFile, SourceRowID,
            TargetTable, ErrorCode, ErrorMessage, LoggedAt
        )
        OUTPUT INSERTED.ErrorLogID
        VALUES
        (?, 'students.csv', ?, 'dw.Dim_Student',
         'PYTHON_TEST_ERROR', ?, SYSDATETIME());
    """, batch_id, test_source_row_id, test_error_message)

    error_log_id = cursor.fetchone()[0]

    cursor.execute("""
        SELECT
            ErrorLogID, BatchID, SourceFile, SourceRowID,
            TargetTable, ErrorCode, ErrorMessage
        FROM dbo.ETL_ErrorLog
        WHERE ErrorLogID = ?;
    """, error_log_id)

    row = cursor.fetchone()

    assert row is not None
    assert row.ErrorLogID == error_log_id
    assert row.BatchID == batch_id
    assert row.SourceRowID == test_source_row_id
    assert row.ErrorCode == "PYTHON_TEST_ERROR"
    assert row.ErrorMessage == test_error_message

    print("INSERT TEST PASSED")
    print("READ TEST PASSED")
    print("DATA VALIDATION PASSED")
    print("Temporary record:", row)

    test_passed = True

except Exception as error:
    print("ERROR LOGGING TEST FAILED")
    print(error)

    if connection is not None:
        connection.rollback()

    raise

finally:
    if connection is not None:
        connection.rollback()

        if cursor is not None:
            cursor.close()

        connection.close()

    if test_passed:
        print("SAFE ERROR LOGGING TEST PASSED")
        print("TRANSACTION ROLLED BACK")
        print("NO TEST DATA WAS PERMANENTLY SAVED")
