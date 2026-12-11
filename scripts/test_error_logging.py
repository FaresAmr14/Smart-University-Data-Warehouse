
import pyodbc
import getpass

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
)

connection = None

try:

    connection = pyodbc.connect(connection_string)

    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO dbo.ETL_ErrorLog
        (
            BatchID,
            SourceFile,
            SourceRowID,
            TargetTable,
            ErrorCode,
            ErrorMessage,
            LoggedAt
        )
        VALUES
        (
            6,
            'students.csv',
            'PYTHON_TEST_001',
            'dw.Dim_Student',
            'PYTHON_TEST_ERROR',
            'Python error logging test successful.',
            SYSDATETIME()
        );
    """)

    connection.commit()

    print("PYTHON ERROR LOGGING TEST PASSED")

    cursor.execute("""
        SELECT
            ErrorLogID,
            BatchID,
            SourceFile,
            SourceRowID,
            TargetTable,
            ErrorCode,
            ErrorMessage
        FROM dbo.ETL_ErrorLog
        WHERE BatchID = 6
          AND SourceRowID = 'PYTHON_TEST_001';
    """)

    for row in cursor.fetchall():
        print(row)


    except Exception as error:

        print("\n" + "=" * 60)
        print("TRANSFORMATION FAILED")
        print("=" * 60)

        print(error)

        if connection:

            # Rollback all uncommitted DW changes first.
            try:
                connection.rollback()
            except Exception as rollback_error:
                print("Rollback failed:", rollback_error)

            if batch_id is not None:

                # Log the transformation error independently.
                try:
                    log_etl_error(
                        connection=connection,
                        batch_id=batch_id,
                        source_file=None,
                        source_row_id=None,
                        target_table="DW Transformation Pipeline",
                        error_code="TRANSFORMATION_FAILED",
                        error_message=str(error)
                    )

                    print("ERROR SUCCESSFULLY LOGGED IN SQL SERVER")

                except Exception as log_error:
                    print("Could not log ETL error:", log_error)

                # Mark the ETL batch as failed.
                try:
                    fail_batch(connection, batch_id)
                    print("ETL Batch marked as Failed.")

                except Exception as batch_error:
                    print("Could not update failed batch:", batch_error)


finally:

    if connection:
        connection.close()
