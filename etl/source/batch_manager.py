from etl.common.config import (
    SOURCE_PIPELINE,
    SOURCE_SYSTEM
)


def create_etl_batch(cursor):
    """
    Create a new source ETL batch with Running status.
    """

    sql = """
        INSERT INTO dbo.ETL_Batch
        (
            PipelineName,
            SourceSystem,
            StartedAt,
            BatchStatus,
            RowsRead,
            RowsInserted,
            RowsUpdated,
            RowsRejected,
            RowsSkipped
        )

        OUTPUT INSERTED.BatchID

        VALUES
        (
            ?,
            ?,
            SYSDATETIME(),
            'Running',
            0,
            0,
            0,
            0,
            0
        );
    """

    cursor.execute(
        sql,
        SOURCE_PIPELINE,
        SOURCE_SYSTEM
    )

    batch_id = cursor.fetchone()[0]

    cursor.connection.commit()

    return batch_id


def complete_etl_batch(cursor, batch_id, totals):
    """
    Mark an ETL batch as Completed and save its metrics.
    """

    sql = """
        UPDATE dbo.ETL_Batch
        SET
            CompletedAt = SYSDATETIME(),
            BatchStatus = 'Completed',
            RowsRead = ?,
            RowsInserted = ?,
            RowsUpdated = ?,
            RowsRejected = 0,
            RowsSkipped = ?
        WHERE BatchID = ?;
    """

    cursor.execute(
        sql,
        totals["rows_read"],
        totals["rows_inserted"],
        totals["rows_updated"],
        totals["rows_skipped"],
        batch_id
    )

    cursor.connection.commit()


def log_etl_error(cursor, batch_id, error_message):
    """
    Record a source ETL failure in ETL_ErrorLog.
    """

    sql = """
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
            ?,
            NULL,
            NULL,
            'Staging',
            'SOURCE_ETL_FAILED',
            ?,
            SYSDATETIME()
        );
    """

    cursor.execute(
        sql,
        batch_id,
        str(error_message)
    )

    cursor.connection.commit()


def fail_etl_batch(cursor, batch_id, error_message):
    """
    Log the error and mark the batch as Failed.

    Logging and status update are handled separately,
    preserving the original pipeline behavior.
    """

    try:
        log_etl_error(
            cursor,
            batch_id,
            error_message
        )

    except Exception as logging_error:
        print(
            "WARNING: Could not write ETL error log:",
            logging_error
        )

    try:
        cursor.execute(
            """
            UPDATE dbo.ETL_Batch
            SET
                BatchStatus = 'Failed',
                CompletedAt = SYSDATETIME()
            WHERE BatchID = ?;
            """,
            batch_id
        )

        cursor.connection.commit()

    except Exception as status_error:
        cursor.connection.rollback()

        print(
            "WARNING: Could not update batch status:",
            status_error
        )
