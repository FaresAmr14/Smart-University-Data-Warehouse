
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
batch_id = None

try:
    connection = pyodbc.connect(connection_string)
    cursor = connection.cursor()

    # Create a dedicated test batch.
    cursor.execute("""
        INSERT INTO dbo.ETL_Batch
        (
            PipelineName,
            SourceSystem,
            StartedAt,
            BatchStatus,
            RowsRead,
            RowsInserted,
            RowsUpdated,
            RowsRejected
        )
        OUTPUT INSERTED.BatchID
        VALUES
        (
            'ERROR_HANDLING_TEST',
            'PYTHON_TEST',
            SYSDATETIME(),
            'Running',
            0, 0, 0, 0
        );
    """)

    batch_id = cursor.fetchone()[0]
    connection.commit()

    print("Test Batch ID:", batch_id)

    # Simulate a transformation failure.
    simulated_error = "Simulated transformation failure for testing."

    connection.rollback()

    # Log the error independently.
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
        VALUES (?, NULL, NULL, ?, ?, ?, SYSDATETIME());
    """,
        batch_id,
        "DW Transformation Pipeline",
        "TRANSFORMATION_FAILED",
        simulated_error
    )

    connection.commit()

    # Mark batch as failed.
    cursor.execute("""
        UPDATE dbo.ETL_Batch
        SET
            BatchStatus = 'Failed',
            CompletedAt = SYSDATETIME()
        WHERE BatchID = ?;
    """, batch_id)

    connection.commit()

    # Verify both records.
    cursor.execute("""
        SELECT
            b.BatchID,
            b.BatchStatus,
            e.ErrorCode,
            e.ErrorMessage
        FROM dbo.ETL_Batch b
        INNER JOIN dbo.ETL_ErrorLog e
            ON b.BatchID = e.BatchID
        WHERE b.BatchID = ?;
    """, batch_id)

    result = cursor.fetchone()

    print("\nERROR HANDLING TEST RESULT")
    print(result)

    if result and result[1] == "Failed":
        print("\nERROR HANDLING TEST PASSED")
    else:
        print("\nERROR HANDLING TEST FAILED")

except Exception as error:
    if connection:
        connection.rollback()

    print("TEST FAILED:", error)

finally:
    if connection:
        connection.close()
