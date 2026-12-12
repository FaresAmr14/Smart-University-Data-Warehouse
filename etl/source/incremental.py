from etl.common.config import SOURCE_PIPELINE, SOURCE_SYSTEM
from etl.source.hashing import generate_row_hash


def get_latest_hashes(cursor, source):
    """
    Retrieve the latest successfully loaded version of each source record.

    Only records belonging to Completed source ETL batches are trusted.
    Running and Failed batches are excluded.
    """

    table_name = source["table"]
    key_column = source["key"]

    sql = f"""
        WITH LatestVersions AS
        (
            SELECT
                S.{key_column} AS SourceID,
                S.RowHash,
                ROW_NUMBER() OVER
                (
                    PARTITION BY S.{key_column}
                    ORDER BY
                        S.BatchID DESC,
                        S.Staging{table_name}ID DESC
                ) AS RowNumber

            FROM stg.{table_name} AS S

            INNER JOIN dbo.ETL_Batch AS B
                ON S.BatchID = B.BatchID

            WHERE
                B.PipelineName = ?
                AND B.SourceSystem = ?
                AND B.BatchStatus = 'Completed'
        )

        SELECT
            SourceID,
            RowHash
        FROM LatestVersions
        WHERE RowNumber = 1;
    """

    cursor.execute(
        sql,
        SOURCE_PIPELINE,
        SOURCE_SYSTEM
    )

    return {
        row.SourceID: bytes(row.RowHash)
        for row in cursor.fetchall()
    }


def classify_records(records, source, previous_hashes):
    """
    Classify source records into:
    - New records
    - Changed records
    - Unchanged records

    Returns:
        new_records,
        changed_records,
        rows_skipped
    """

    new_records = []
    changed_records = []
    rows_skipped = 0

    for index, record in enumerate(records, start=1):

        source_id = record.get(source["key"])

        if source_id is None or str(source_id).strip() == "":
            raise ValueError(
                f"Missing source ID in {source['file']} "
                f"at row {index}"
            )

        source_id = str(source_id)

        current_hash = generate_row_hash(record)

        previous_hash = previous_hashes.get(source_id)

        if previous_hash is None:

            new_records.append(
                (index, record, current_hash)
            )

        elif previous_hash != current_hash:

            changed_records.append(
                (index, record, current_hash)
            )

        else:

            rows_skipped += 1

    return (
        new_records,
        changed_records,
        rows_skipped
    )
