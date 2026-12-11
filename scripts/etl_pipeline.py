
import csv
import json
import hashlib
import getpass
import pyodbc

from pathlib import Path
from datetime import datetime


# ============================================================
# CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "sources"

SERVER = "10.211.55.3,1433"
DATABASE = "SmartUniversityDW"
DRIVER = "ODBC Driver 18 for SQL Server"

SOURCE_SYSTEM = "CSV_JSON_Files"
PIPELINE_NAME = "Smart University ETL Pipeline"

BATCH_SIZE = 5000


# ============================================================
# SOURCE CONFIGURATION
# ============================================================

SOURCES = [
    {
        "table": "Department",
        "file": "departments.json",
        "format": "json",
        "key": "SourceDepartmentID",
        "fields": [
            "DepartmentName",
            "FacultyName",
        ],
    },
    {
        "table": "Course",
        "file": "courses.csv",
        "format": "csv",
        "key": "SourceCourseID",
        "fields": [
            "CourseName",
            "CreditHours",
            "CourseLevel",
        ],
    },
    {
        "table": "Student",
        "file": "students.csv",
        "format": "csv",
        "key": "SourceStudentID",
        "fields": [
            "FirstName",
            "LastName",
            "Gender",
            "DateOfBirth",
            "Email",
        ],
    },
    {
        "table": "Enrollment",
        "file": "enrollments.json",
        "format": "json",
        "key": "SourceEnrollmentID",
        "fields": [
            "SourceStudentID",
            "SourceCourseID",
            "SourceDepartmentID",
            "EnrollmentDate",
            "AcademicYear",
            "SemesterName",
            "Grade",
            "EnrollmentStatus",
        ],
    },
]


# ============================================================
# DATABASE CONNECTION
# ============================================================

def get_connection():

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
# HASH GENERATION
# IMPORTANT: Keep identical to the original pipeline.
# ============================================================

def generate_row_hash(record):

    record_json = json.dumps(
        record,
        sort_keys=True,
        ensure_ascii=False
    )

    return hashlib.sha256(
        record_json.encode("utf-8")
    ).digest()


# ============================================================
# READ SOURCE FILES
# ============================================================

def read_source_file(source):

    file_path = DATA_DIR / source["file"]

    if not file_path.exists():
        raise FileNotFoundError(
            f"Source file not found: {file_path}"
        )

    if source["format"] == "csv":

        with open(
            file_path,
            "r",
            encoding="utf-8-sig",
            newline=""
        ) as file:

            return list(csv.DictReader(file))

    if source["format"] == "json":

        with open(
            file_path,
            "r",
            encoding="utf-8"
        ) as file:

            records = json.load(file)

        if not isinstance(records, list):
            raise ValueError(
                f"{source['file']} must contain a JSON list."
            )

        return records

    raise ValueError(
        f"Unsupported file format: {source['format']}"
    )


# ============================================================
# CREATE ETL BATCH
# ============================================================

def create_etl_batch(cursor):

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
        PIPELINE_NAME,
        SOURCE_SYSTEM
    )

    batch_id = cursor.fetchone()[0]

    cursor.connection.commit()

    return batch_id


# ============================================================
# GET LATEST SUCCESSFUL VERSION OF EACH SOURCE RECORD
# ============================================================

def get_latest_hashes(cursor, source):

    table_name = source["table"]
    key_column = source["key"]

    # Only completed source ETL batches are trusted.
    # Running and Failed batches are deliberately excluded.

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
        PIPELINE_NAME,
        SOURCE_SYSTEM
    )

    return {
        row.SourceID: bytes(row.RowHash)
        for row in cursor.fetchall()
    }


# ============================================================
# BUILD INSERT STATEMENT
# ============================================================

def build_insert_sql(source):

    table_name = source["table"]

    columns = (
        [source["key"]]
        + source["fields"]
        + [
            "SourceSystem",
            "SourceFile",
            "SourceRowID",
            "BatchID",
            "LoadedAt",
            "RowHash",
        ]
    )

    column_sql = ", ".join(columns)

    # LoadedAt is generated by SQL Server.
    # RowHash must remain the final parameter.

    placeholders = ", ".join(
        ["?"] * (len(columns) - 1)
    )

    values_sql = (
        placeholders.rsplit(",", 1)[0]
        + ", SYSUTCDATETIME(), ?"
    )

    return f"""
        INSERT INTO stg.{table_name}
        (
            {column_sql}
        )
        VALUES
        (
            {values_sql}
        );
    """



# ============================================================
# INCREMENTAL LOAD FOR ONE SOURCE
# ============================================================

def load_source(cursor, source, batch_id):

    table_name = source["table"]

    print("\n" + "=" * 60)
    print(f"PROCESSING: {table_name}")
    print("=" * 60)

    # Read source records.
    records = read_source_file(source)

    rows_read = len(records)

    # Get the latest successfully loaded version of each ID.
    previous_hashes = get_latest_hashes(
        cursor,
        source
    )

    new_records = []
    changed_records = []

    rows_skipped = 0

    # Compare records using RowHash.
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

    # Prepare database insert.
    insert_sql = build_insert_sql(source)

    records_to_insert = (
        new_records + changed_records
    )

    values = []

    for index, record, row_hash in records_to_insert:

        row_values = [
            record.get(source["key"])
        ]

        for field in source["fields"]:
            row_values.append(record.get(field))

        row_values.extend([
            SOURCE_SYSTEM,
            source["file"],
            str(index),
            batch_id,
            row_hash,
        ])

        values.append(tuple(row_values))

    # Insert new and changed versions.
    inserted_physical_rows = 0

    for start in range(0, len(values), BATCH_SIZE):

        chunk = values[
            start:start + BATCH_SIZE
        ]

        cursor.executemany(
            insert_sql,
            chunk
        )

        inserted_physical_rows += len(chunk)

    # Commit this source table.
    # If a later source fails, the batch will be marked Failed.
    cursor.connection.commit()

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
# COMPLETE ETL BATCH
# ============================================================

def complete_etl_batch(
    cursor,
    batch_id,
    totals
):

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


# ============================================================
# LOG PIPELINE ERROR
# ============================================================

def log_etl_error(cursor, batch_id, error_message):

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


# ============================================================
# FAIL ETL BATCH
# ============================================================

def fail_etl_batch(cursor, batch_id, error_message):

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


# ============================================================
# MAIN PIPELINE
# ============================================================

def main():

    connection = None
    cursor = None
    batch_id = None

    print("\n")
    print("=" * 60)
    print("SMART UNIVERSITY DATA WAREHOUSE")
    print("INCREMENTAL SOURCE ETL PIPELINE")
    print("=" * 60)

    try:

        # Connect to SQL Server.
        connection = get_connection()
        cursor = connection.cursor()

        print("\nSQL Server connection successful.")

        # Create new batch.
        batch_id = create_etl_batch(cursor)

        print(f"\nNew Batch ID: {batch_id}")

        totals = {
            "rows_read": 0,
            "rows_inserted": 0,
            "rows_updated": 0,
            "rows_skipped": 0,
        }

        # Process all source files.
        for source in SOURCES:

            result = load_source(
                cursor,
                source,
                batch_id
            )

            for key in totals:

                totals[key] += result[key]

        # Complete batch.
        complete_etl_batch(
            cursor,
            batch_id,
            totals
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
