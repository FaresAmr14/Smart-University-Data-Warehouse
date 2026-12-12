
import pyodbc
import getpass
from datetime import datetime

from etl.common.logging_config import (
    get_logger,
    log_pipeline_start,
    log_pipeline_success,
    log_pipeline_failure,
)


# ============================================================
# CONFIGURATION
# ============================================================

SERVER = "10.211.55.3,1433"
DATABASE = "SmartUniversityDW"
DRIVER = "ODBC Driver 18 for SQL Server"

SOURCE_PIPELINE = "Smart University ETL Pipeline"
DW_PIPELINE = "DW_Transformation_Load"

SOURCE_SYSTEM = "CSV_JSON_Files"

# Batch 4 was already loaded successfully into the DW.
BASELINE_STAGING_BATCH_ID = 4

MAX_DATE = "9999-12-31 23:59:59.9999999"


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
# SQL EXECUTION HELPERS
# ============================================================

def execute_count(cursor, sql, params=()):

    cursor.execute(sql, params)

    while cursor.description is None:

        if not cursor.nextset():
            return 0

    result = cursor.fetchone()

    return int(result[0]) if result else 0


def get_count(cursor, sql, params=()):

    cursor.execute(sql, params)

    result = cursor.fetchone()

    return int(result[0]) if result else 0


# ============================================================
# ERROR LOGGING
# ============================================================

def log_etl_error(
    connection,
    batch_id,
    error_message
):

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
            ?,
            NULL,
            NULL,
            'DW Transformation Pipeline',
            'TRANSFORMATION_FAILED',
            ?,
            SYSDATETIME()
        );
    """,
        batch_id,
        str(error_message)
    )

    connection.commit()


# ============================================================
# FIND PENDING STAGING BATCHES
# ============================================================


def get_pending_staging_batches(cursor):

    print("\nChecking pending Staging Batches...")

    sql = """
        SELECT
            source.BatchID

        FROM dbo.ETL_Batch source

        WHERE
            source.PipelineName = ?
            AND source.SourceSystem = ?
            AND source.BatchStatus = 'Completed'
            AND source.BatchID > ?

            AND
            (
                EXISTS (
                    SELECT 1
                    FROM stg.Department
                    WHERE BatchID = source.BatchID
                )

                OR EXISTS (
                    SELECT 1
                    FROM stg.Course
                    WHERE BatchID = source.BatchID
                )

                OR EXISTS (
                    SELECT 1
                    FROM stg.Student
                    WHERE BatchID = source.BatchID
                )

                OR EXISTS (
                    SELECT 1
                    FROM stg.Enrollment
                    WHERE BatchID = source.BatchID
                )
            )

            AND NOT EXISTS
            (
                SELECT 1

                FROM dbo.ETL_Batch dw

                WHERE
                    dw.PipelineName = ?
                    AND dw.SourceSystem =
                        CONCAT(
                            'Staging_Batch_',
                            source.BatchID
                        )
                    AND dw.BatchStatus = 'Completed'
            )

        ORDER BY source.BatchID;
    """

    cursor.execute(
        sql,
        SOURCE_PIPELINE,
        SOURCE_SYSTEM,
        BASELINE_STAGING_BATCH_ID,
        DW_PIPELINE
    )

    batches = [
        int(row.BatchID)
        for row in cursor.fetchall()
    ]

    print("Pending Staging Batches:", batches)

    return batches


# ============================================================
# CREATE DW ETL BATCH
# ============================================================

def create_batch(connection, staging_batch_id):

    cursor = connection.cursor()

    source_system = f"Staging_Batch_{staging_batch_id}"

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
    """,
        DW_PIPELINE,
        source_system
    )

    batch_id = int(cursor.fetchone()[0])

    connection.commit()

    return batch_id


# ============================================================
# STEP 1: LOAD DIM_DEPARTMENT
# TYPE 1
# ============================================================

def load_departments(cursor, staging_batch_id):

    print("\nSTEP 1: Loading Dim_Department...")

    updated = execute_count(cursor, """

        WITH SourceRows AS
        (
            SELECT
                SourceDepartmentID,
                DepartmentName,
                FacultyName,

                ROW_NUMBER() OVER
                (
                    PARTITION BY SourceDepartmentID
                    ORDER BY StagingDepartmentID DESC
                ) AS rn

            FROM stg.Department

            WHERE BatchID = ?
        )

        UPDATE d

        SET
            d.DepartmentName = s.DepartmentName,
            d.FacultyName = NULLIF(s.FacultyName, '')

        FROM dw.Dim_Department d

        INNER JOIN SourceRows s
            ON d.DepartmentID = s.SourceDepartmentID

        WHERE
            s.rn = 1
            AND
            (
                ISNULL(d.DepartmentName, '') <>
                    ISNULL(s.DepartmentName, '')

                OR ISNULL(d.FacultyName, '') <>
                    ISNULL(s.FacultyName, '')
            );

        SELECT @@ROWCOUNT;

    """, (staging_batch_id,))

    inserted = execute_count(cursor, """

        WITH SourceRows AS
        (
            SELECT
                SourceDepartmentID,
                DepartmentName,
                FacultyName,

                ROW_NUMBER() OVER
                (
                    PARTITION BY SourceDepartmentID
                    ORDER BY StagingDepartmentID DESC
                ) AS rn

            FROM stg.Department

            WHERE BatchID = ?
        )

        INSERT INTO dw.Dim_Department
        (
            DepartmentID,
            DepartmentName,
            FacultyName
        )

        SELECT
            s.SourceDepartmentID,
            s.DepartmentName,
            NULLIF(s.FacultyName, '')

        FROM SourceRows s

        WHERE
            s.rn = 1

            AND NOT EXISTS
            (
                SELECT 1

                FROM dw.Dim_Department d

                WHERE d.DepartmentID = s.SourceDepartmentID
            );

        SELECT @@ROWCOUNT;

    """, (staging_batch_id,))

    print("Inserted:", inserted)
    print("Updated:", updated)

    return inserted, updated


# ============================================================
# STEP 2: LOAD DIM_COURSE
# TYPE 1
# ============================================================

def load_courses(cursor, staging_batch_id):

    print("\nSTEP 2: Loading Dim_Course...")

    updated = execute_count(cursor, """

        WITH SourceRows AS
        (
            SELECT
                SourceCourseID,
                CourseName,
                CreditHours,
                CourseLevel,

                ROW_NUMBER() OVER
                (
                    PARTITION BY SourceCourseID
                    ORDER BY StagingCourseID DESC
                ) AS rn

            FROM stg.Course

            WHERE BatchID = ?
        )

        UPDATE d

        SET
            d.CourseName = s.CourseName,

            d.CreditHours = TRY_CONVERT(
                DECIMAL(4,1),
                NULLIF(s.CreditHours, '')
            ),

            d.CourseLevel = NULLIF(s.CourseLevel, '')

        FROM dw.Dim_Course d

        INNER JOIN SourceRows s
            ON d.CourseID = s.SourceCourseID

        WHERE
            s.rn = 1

            AND
            (
                ISNULL(d.CourseName, '') <>
                    ISNULL(s.CourseName, '')

                OR ISNULL(d.CreditHours, -1) <>
                    ISNULL(
                        TRY_CONVERT(
                            DECIMAL(4,1),
                            NULLIF(s.CreditHours, '')
                        ),
                        -1
                    )

                OR ISNULL(d.CourseLevel, '') <>
                    ISNULL(s.CourseLevel, '')
            );

        SELECT @@ROWCOUNT;

    """, (staging_batch_id,))

    inserted = execute_count(cursor, """

        WITH SourceRows AS
        (
            SELECT
                SourceCourseID,
                CourseName,
                CreditHours,
                CourseLevel,

                ROW_NUMBER() OVER
                (
                    PARTITION BY SourceCourseID
                    ORDER BY StagingCourseID DESC
                ) AS rn

            FROM stg.Course

            WHERE BatchID = ?
        )

        INSERT INTO dw.Dim_Course
        (
            CourseID,
            CourseName,
            CreditHours,
            CourseLevel
        )

        SELECT
            s.SourceCourseID,
            s.CourseName,

            TRY_CONVERT(
                DECIMAL(4,1),
                NULLIF(s.CreditHours, '')
            ),

            NULLIF(s.CourseLevel, '')

        FROM SourceRows s

        WHERE
            s.rn = 1

            AND NOT EXISTS
            (
                SELECT 1

                FROM dw.Dim_Course d

                WHERE d.CourseID = s.SourceCourseID
            );

        SELECT @@ROWCOUNT;

    """, (staging_batch_id,))

    print("Inserted:", inserted)
    print("Updated:", updated)

    return inserted, updated


# ============================================================
# STEP 3: LOAD DIM_STUDENT
# SCD TYPE 2
# ============================================================

def load_students(cursor, staging_batch_id):

    print("\nSTEP 3: Loading Dim_Student (SCD Type 2)...")

    change_time = datetime.now()

    # Close current version if attributes changed.

    closed = execute_count(cursor, """

        WITH SourceRows AS
        (
            SELECT
                SourceStudentID,
                FirstName,
                LastName,
                Gender,
                DateOfBirth,
                Email,

                ROW_NUMBER() OVER
                (
                    PARTITION BY SourceStudentID
                    ORDER BY StagingStudentID DESC
                ) AS rn

            FROM stg.Student

            WHERE BatchID = ?
        )

        UPDATE d

        SET
            d.EffectiveTo = ?,
            d.IsCurrent = 0

        FROM dw.Dim_Student d

        INNER JOIN SourceRows s
            ON d.StudentID = s.SourceStudentID

        WHERE
            s.rn = 1
            AND d.IsCurrent = 1

            AND EXISTS
            (
                SELECT
                    d.FirstName,
                    d.LastName,
                    d.Gender,
                    d.DateOfBirth,
                    d.Email

                EXCEPT

                SELECT
                    NULLIF(s.FirstName, ''),
                    NULLIF(s.LastName, ''),
                    NULLIF(s.Gender, ''),
                    TRY_CONVERT(
                        date,
                        NULLIF(s.DateOfBirth, '')
                    ),
                    NULLIF(s.Email, '')
            );

        SELECT @@ROWCOUNT;

    """, (staging_batch_id, change_time))

    # Insert new students and new versions.

    inserted = execute_count(cursor, """

        WITH SourceRows AS
        (
            SELECT
                SourceStudentID,
                FirstName,
                LastName,
                Gender,
                DateOfBirth,
                Email,

                ROW_NUMBER() OVER
                (
                    PARTITION BY SourceStudentID
                    ORDER BY StagingStudentID DESC
                ) AS rn

            FROM stg.Student

            WHERE BatchID = ?
        )

        INSERT INTO dw.Dim_Student
        (
            StudentID,
            FirstName,
            LastName,
            Gender,
            DateOfBirth,
            Email,
            EffectiveFrom,
            EffectiveTo,
            IsCurrent,
            VersionNumber
        )

        SELECT
            s.SourceStudentID,

            NULLIF(s.FirstName, ''),
            NULLIF(s.LastName, ''),
            NULLIF(s.Gender, ''),

            TRY_CONVERT(
                date,
                NULLIF(s.DateOfBirth, '')
            ),

            NULLIF(s.Email, ''),

            CASE
                WHEN EXISTS
                (
                    SELECT 1

                    FROM dw.Dim_Student old

                    WHERE old.StudentID = s.SourceStudentID
                )
                THEN ?

                ELSE CONVERT(datetime2, '1900-01-01')
            END,

            CONVERT(
                datetime2(7),
                '9999-12-31 23:59:59.9999999'
            ),

            1,

            ISNULL
            (
                (
                    SELECT MAX(old.VersionNumber)

                    FROM dw.Dim_Student old

                    WHERE old.StudentID = s.SourceStudentID
                ),
                0
            ) + 1

        FROM SourceRows s

        WHERE
            s.rn = 1

            AND NOT EXISTS
            (
                SELECT 1

                FROM dw.Dim_Student d

                WHERE
                    d.StudentID = s.SourceStudentID
                    AND d.IsCurrent = 1
            );

        SELECT @@ROWCOUNT;

    """, (staging_batch_id, change_time))

    print("Old versions closed:", closed)
    print("New versions inserted:", inserted)

    return inserted, closed


# ============================================================
# STEP 4: LOAD DIM_ACADEMICTERM
# ============================================================

def load_academic_terms(cursor, staging_batch_id):

    print("\nSTEP 4: Loading Dim_AcademicTerm...")

    inserted = execute_count(cursor, """

        INSERT INTO dw.Dim_AcademicTerm
        (
            AcademicYear,
            SemesterName,
            StartDate,
            EndDate
        )

        SELECT DISTINCT
            s.AcademicYear,
            s.SemesterName,
            NULL,
            NULL

        FROM stg.Enrollment s

        WHERE
            s.BatchID = ?

            AND NOT EXISTS
            (
                SELECT 1

                FROM dw.Dim_AcademicTerm t

                WHERE
                    t.AcademicYear = s.AcademicYear
                    AND t.SemesterName = s.SemesterName
            );

        SELECT @@ROWCOUNT;

    """, (staging_batch_id,))

    print("Inserted:", inserted)

    return inserted


# ============================================================
# STEP 5: LOAD DIM_TIME
# ============================================================

def load_time(cursor, staging_batch_id):

    print("\nSTEP 5: Loading Dim_Time...")

    inserted = execute_count(cursor, """

        INSERT INTO dw.Dim_Time
        (
            TimeKey,
            FullDate,
            Day,
            Month,
            MonthName,
            Quarter,
            Year
        )

        SELECT DISTINCT

            YEAR(x.EnrollmentDate) * 10000
                + MONTH(x.EnrollmentDate) * 100
                + DAY(x.EnrollmentDate),

            x.EnrollmentDate,

            DAY(x.EnrollmentDate),
            MONTH(x.EnrollmentDate),

            DATENAME(MONTH, x.EnrollmentDate),

            DATEPART(QUARTER, x.EnrollmentDate),

            YEAR(x.EnrollmentDate)

        FROM
        (
            SELECT
                TRY_CONVERT(date, EnrollmentDate) AS EnrollmentDate

            FROM stg.Enrollment

            WHERE BatchID = ?

        ) x

        WHERE
            x.EnrollmentDate IS NOT NULL

            AND NOT EXISTS
            (
                SELECT 1

                FROM dw.Dim_Time t

                WHERE t.FullDate = x.EnrollmentDate
            );

        SELECT @@ROWCOUNT;

    """, (staging_batch_id,))

    print("Inserted:", inserted)

    return inserted


# ============================================================
# STEP 6: VALIDATE ENROLLMENTS
# ============================================================

def validate_enrollments(cursor, staging_batch_id):

    print("\nSTEP 6: Validating Enrollment records...")

    invalid = get_count(cursor, """

        SELECT COUNT(*)

        FROM stg.Enrollment

        WHERE
            BatchID = ?

            AND
            (
                TRY_CONVERT(date, EnrollmentDate) IS NULL

                OR
                (
                    NULLIF(Grade, '') IS NOT NULL

                    AND
                    (
                        TRY_CONVERT(
                            decimal(5,2),
                            Grade
                        ) IS NULL

                        OR TRY_CONVERT(
                            decimal(5,2),
                            Grade
                        ) < 0

                        OR TRY_CONVERT(
                            decimal(5,2),
                            Grade
                        ) > 100
                    )
                )
            );

    """, (staging_batch_id,))

    if invalid:

        raise Exception(
            f"{invalid} enrollment records have invalid dates or grades."
        )

    # Verify all dimension references, including
    # the student's historical version at EnrollmentDate.

    missing = get_count(cursor, """

        SELECT COUNT(*)

        FROM stg.Enrollment e

        LEFT JOIN dw.Dim_Student s

            ON s.StudentID = e.SourceStudentID

            AND CONVERT(
                datetime2,
                TRY_CONVERT(date, e.EnrollmentDate)
            ) >= s.EffectiveFrom

            AND CONVERT(
                datetime2,
                TRY_CONVERT(date, e.EnrollmentDate)
            ) < s.EffectiveTo

        LEFT JOIN dw.Dim_Course c

            ON c.CourseID = e.SourceCourseID

        LEFT JOIN dw.Dim_Department d

            ON d.DepartmentID = e.SourceDepartmentID

        LEFT JOIN dw.Dim_AcademicTerm a

            ON a.AcademicYear = e.AcademicYear
            AND a.SemesterName = e.SemesterName

        LEFT JOIN dw.Dim_Time t

            ON t.FullDate = TRY_CONVERT(
                date,
                e.EnrollmentDate
            )

        WHERE
            e.BatchID = ?

            AND
            (
                s.StudentKey IS NULL
                OR c.CourseKey IS NULL
                OR d.DepartmentKey IS NULL
                OR a.AcademicTermKey IS NULL
                OR t.TimeKey IS NULL
            );

    """, (staging_batch_id,))

    if missing:

        raise Exception(
            f"{missing} enrollment records have unresolved dimension references."
        )

    print("Invalid enrollments:", invalid)
    print("Missing dimension references:", missing)

    return invalid, missing


# ============================================================
# STEP 7: LOAD FACT_ENROLLMENT
# INSERT + UPDATE
# ============================================================

def load_fact(cursor, staging_batch_id):

    print("\nSTEP 7: Loading Fact_Enrollment...")

    # First update existing enrollment records.

    updated = execute_count(cursor, """

        WITH SourceRows AS
        (
            SELECT
                e.*,

                ROW_NUMBER() OVER
                (
                    PARTITION BY e.SourceEnrollmentID
                    ORDER BY e.StagingEnrollmentID DESC
                ) AS rn

            FROM stg.Enrollment e

            WHERE e.BatchID = ?
        )

        UPDATE f

        SET
            f.StudentKey = s.StudentKey,
            f.CourseKey = c.CourseKey,
            f.DepartmentKey = d.DepartmentKey,
            f.TimeKey = t.TimeKey,
            f.AcademicTermKey = a.AcademicTermKey,
            f.EnrollmentCount = 1,

            f.Grade = TRY_CONVERT(
                decimal(5,2),
                NULLIF(e.Grade, '')
            ),

            f.EnrollmentStatus = NULLIF(
                e.EnrollmentStatus,
                ''
            )

        FROM dw.Fact_Enrollment f

        INNER JOIN SourceRows e

            ON f.EnrollmentID = e.SourceEnrollmentID

        INNER JOIN dw.Dim_Student s

            ON s.StudentID = e.SourceStudentID

            AND CONVERT(
                datetime2,
                TRY_CONVERT(date, e.EnrollmentDate)
            ) >= s.EffectiveFrom

            AND CONVERT(
                datetime2,
                TRY_CONVERT(date, e.EnrollmentDate)
            ) < s.EffectiveTo

        INNER JOIN dw.Dim_Course c

            ON c.CourseID = e.SourceCourseID

        INNER JOIN dw.Dim_Department d

            ON d.DepartmentID = e.SourceDepartmentID

        INNER JOIN dw.Dim_Time t

            ON t.FullDate = TRY_CONVERT(
                date,
                e.EnrollmentDate
            )

        INNER JOIN dw.Dim_AcademicTerm a

            ON a.AcademicYear = e.AcademicYear
            AND a.SemesterName = e.SemesterName

        WHERE e.rn = 1;

        SELECT @@ROWCOUNT;

    """, (staging_batch_id,))

    # Then insert enrollment records that do not exist.

    inserted = execute_count(cursor, """

        WITH SourceRows AS
        (
            SELECT
                e.*,

                ROW_NUMBER() OVER
                (
                    PARTITION BY e.SourceEnrollmentID
                    ORDER BY e.StagingEnrollmentID DESC
                ) AS rn

            FROM stg.Enrollment e

            WHERE e.BatchID = ?
        )

        INSERT INTO dw.Fact_Enrollment
        (
            EnrollmentID,
            StudentKey,
            CourseKey,
            DepartmentKey,
            TimeKey,
            AcademicTermKey,
            EnrollmentCount,
            Grade,
            EnrollmentStatus
        )

        SELECT

            e.SourceEnrollmentID,

            s.StudentKey,
            c.CourseKey,
            d.DepartmentKey,
            t.TimeKey,
            a.AcademicTermKey,

            1,

            TRY_CONVERT(
                decimal(5,2),
                NULLIF(e.Grade, '')
            ),

            NULLIF(e.EnrollmentStatus, '')

        FROM SourceRows e

        INNER JOIN dw.Dim_Student s

            ON s.StudentID = e.SourceStudentID

            AND CONVERT(
                datetime2,
                TRY_CONVERT(date, e.EnrollmentDate)
            ) >= s.EffectiveFrom

            AND CONVERT(
                datetime2,
                TRY_CONVERT(date, e.EnrollmentDate)
            ) < s.EffectiveTo

        INNER JOIN dw.Dim_Course c

            ON c.CourseID = e.SourceCourseID

        INNER JOIN dw.Dim_Department d

            ON d.DepartmentID = e.SourceDepartmentID

        INNER JOIN dw.Dim_Time t

            ON t.FullDate = TRY_CONVERT(
                date,
                e.EnrollmentDate
            )

        INNER JOIN dw.Dim_AcademicTerm a

            ON a.AcademicYear = e.AcademicYear
            AND a.SemesterName = e.SemesterName

        WHERE
            e.rn = 1

            AND NOT EXISTS
            (
                SELECT 1

                FROM dw.Fact_Enrollment f

                WHERE f.EnrollmentID = e.SourceEnrollmentID
            );

        SELECT @@ROWCOUNT;

    """, (staging_batch_id,))

    print("Inserted:", inserted)
    print("Updated:", updated)

    return inserted, updated


# ============================================================
# STEP 8: DATA LINEAGE
# ============================================================

def record_lineage(
    cursor,
    dw_batch_id,
    staging_batch_id
):

    print("\nSTEP 8: Recording Data Lineage...")

    mappings = [
        ("Department", "Dim_Department"),
        ("Course", "Dim_Course"),
        ("Student", "Dim_Student"),
        ("Enrollment", "Dim_AcademicTerm"),
        ("Enrollment", "Dim_Time"),
        ("Enrollment", "Fact_Enrollment"),
    ]

    total = 0

    for source_table, target_table in mappings:

        source_file_column = "SourceFile"
        source_row_column = "SourceRowID"

        staging_table = f"stg.{source_table}"

        sql = f"""

            INSERT INTO dbo.Data_Lineage
            (
                BatchID,
                SourceSystem,
                SourceFile,
                SourceRowID,
                TargetSchema,
                TargetTable,
                TransformationNote,
                RecordedAt
            )

            SELECT

                ?,
                s.SourceSystem,
                s.{source_file_column},
                s.{source_row_column},
                'dw',
                ?,
                ?,
                SYSDATETIME()

            FROM {staging_table} s

            WHERE
                s.BatchID = ?

                AND NOT EXISTS
                (
                    SELECT 1

                    FROM dbo.Data_Lineage l

                    WHERE
                        l.BatchID = ?
                        AND l.SourceFile = s.SourceFile
                        AND l.SourceRowID = s.SourceRowID
                        AND l.TargetSchema = 'dw'
                        AND l.TargetTable = ?
                );

            SELECT @@ROWCOUNT;

        """

        inserted = execute_count(
            cursor,
            sql,
            (
                dw_batch_id,
                target_table,
                f"Incremental transformation from {source_table}",
                staging_batch_id,
                dw_batch_id,
                target_table
            )
        )

        total += inserted

    print("Lineage records inserted:", total)

    return total


# ============================================================
# GET STAGING ROW COUNTS
# ============================================================

def get_staging_rows_read(cursor, staging_batch_id):

    return get_count(cursor, """

        SELECT

            (SELECT COUNT(*)
             FROM stg.Department
             WHERE BatchID = ?)

          + (SELECT COUNT(*)
             FROM stg.Course
             WHERE BatchID = ?)

          + (SELECT COUNT(*)
             FROM stg.Student
             WHERE BatchID = ?)

          + (SELECT COUNT(*)
             FROM stg.Enrollment
             WHERE BatchID = ?);

    """, (
        staging_batch_id,
        staging_batch_id,
        staging_batch_id,
        staging_batch_id
    ))


# ============================================================
# COMPLETE DW BATCH
# ============================================================

def complete_batch(
    connection,
    dw_batch_id,
    rows_read,
    rows_inserted,
    rows_updated
):

    cursor = connection.cursor()

    cursor.execute("""

        UPDATE dbo.ETL_Batch

        SET
            BatchStatus = 'Completed',
            CompletedAt = SYSDATETIME(),
            RowsRead = ?,
            RowsInserted = ?,
            RowsUpdated = ?,
            RowsRejected = 0,
            RowsSkipped = 0

        WHERE BatchID = ?;

    """,
        rows_read,
        rows_inserted,
        rows_updated,
        dw_batch_id
    )

    connection.commit()


# ============================================================
# FAIL DW BATCH
# ============================================================

def fail_batch(connection, dw_batch_id):

    cursor = connection.cursor()

    cursor.execute("""

        UPDATE dbo.ETL_Batch

        SET
            BatchStatus = 'Failed',
            CompletedAt = SYSDATETIME()

        WHERE BatchID = ?;

    """, dw_batch_id)

    connection.commit()


# ============================================================
# FINAL VALIDATION
# ============================================================

def print_final_counts(cursor):

    print("\n")
    print("=" * 65)
    print("FINAL DATA WAREHOUSE COUNTS")
    print("=" * 65)

    tables = [
        "dw.Dim_Department",
        "dw.Dim_Course",
        "dw.Dim_Student",
        "dw.Dim_AcademicTerm",
        "dw.Dim_Time",
        "dw.Fact_Enrollment"
    ]

    for table in tables:

        count = get_count(
            cursor,
            f"SELECT COUNT(*) FROM {table}"
        )

        print(f"{table}: {count:,}")


# ============================================================
# PROCESS ONE STAGING BATCH
# ============================================================

def process_staging_batch(
    connection,
    staging_batch_id
):

    dw_batch_id = None
    logger = get_logger("DWTransformation")
    logger.info(
        "STAGING BATCH PROCESSING STARTED | StagingBatchID=%s",
        staging_batch_id
    )

    print("\n")
    print("=" * 65)
    print("PROCESSING STAGING BATCH:", staging_batch_id)
    print("=" * 65)

    try:

        # Create DW batch separately so failure can be recorded.

        dw_batch_id = create_batch(
            connection,
            staging_batch_id
        )

        print("DW Batch ID:", dw_batch_id)

        cursor = connection.cursor()

        # All transformation operations are atomic.

        try:

            rows_read = get_staging_rows_read(
                cursor,
                staging_batch_id
            )

            print("Staging Rows Read:", rows_read)

            department_inserted, department_updated = \
                load_departments(cursor, staging_batch_id)

            course_inserted, course_updated = \
                load_courses(cursor, staging_batch_id)

            student_inserted, student_closed = \
                load_students(cursor, staging_batch_id)

            term_inserted = load_academic_terms(
                cursor,
                staging_batch_id
            )

            time_inserted = load_time(
                cursor,
                staging_batch_id
            )

            validate_enrollments(
                cursor,
                staging_batch_id
            )

            fact_inserted, fact_updated = load_fact(
                cursor,
                staging_batch_id
            )

            lineage_inserted = record_lineage(
                cursor,
                dw_batch_id,
                staging_batch_id
            )

            # Final fact validation for this source batch.

            expected = get_count(cursor, """

                SELECT COUNT(DISTINCT SourceEnrollmentID)

                FROM stg.Enrollment

                WHERE BatchID = ?;

            """, (staging_batch_id,))

            actual = get_count(cursor, """

                SELECT COUNT(DISTINCT f.EnrollmentID)

                FROM dw.Fact_Enrollment f

                INNER JOIN stg.Enrollment e

                    ON f.EnrollmentID = e.SourceEnrollmentID

                WHERE e.BatchID = ?;

            """, (staging_batch_id,))

            if actual != expected:

                raise Exception(
                    f"Fact validation failed. "
                    f"Expected {expected}, found {actual}."
                )

            rows_inserted = (
                department_inserted
                + course_inserted
                + student_inserted
                + term_inserted
                + time_inserted
                + fact_inserted
            )

            rows_updated = (
                department_updated
                + course_updated
                + student_closed
                + fact_updated
            )

            # Commit transformations and lineage together.

            connection.commit()

        except Exception:

            connection.rollback()
            raise

        # Mark DW batch Completed only after successful commit.

        complete_batch(
            connection,
            dw_batch_id,
            rows_read,
            rows_inserted,
            rows_updated
        )

        print("\n")
        print("=" * 65)
        print("STAGING BATCH TRANSFORMED SUCCESSFULLY")
        print("=" * 65)

        print("Staging Batch ID:", staging_batch_id)
        print("DW Batch ID:", dw_batch_id)
        print("Rows Read:", rows_read)
        print("Rows Inserted:", rows_inserted)
        print("Rows Updated:", rows_updated)
        print("Rows Rejected: 0")
        print("Lineage Records:", lineage_inserted)
        print("Batch Status: Completed")
        logger.info(
            "DW BATCH COMPLETED | StagingBatchID=%s | DWBatchID=%s "
            "| RowsRead=%s | RowsInserted=%s | RowsUpdated=%s | LineageRecords=%s",
            staging_batch_id, dw_batch_id, rows_read,
            rows_inserted, rows_updated, lineage_inserted
        )

        return True

    except Exception as error:

        print("\n")
        print("=" * 65)
        print("TRANSFORMATION FAILED")
        print("=" * 65)

        print("Staging Batch ID:", staging_batch_id)
        print("Error:", error)
        log_pipeline_failure(logger, DW_PIPELINE, error, dw_batch_id)

        connection.rollback()

        if dw_batch_id is not None:

            try:

                log_etl_error(
                    connection,
                    dw_batch_id,
                    error
                )

                print("ERROR SUCCESSFULLY LOGGED IN SQL SERVER")
                logger.info(
                    "TRANSFORMATION ERROR SAVED TO SQL SERVER | DWBatchID=%s",
                    dw_batch_id
                )

            except Exception as log_error:

                print("Could not log error:", log_error)

            try:

                fail_batch(
                    connection,
                    dw_batch_id
                )

                print("DW Batch marked as Failed.")

            except Exception as batch_error:

                print("Could not update batch status:", batch_error)
                logger.exception(
                    "FAILED TO MARK DW BATCH AS FAILED | DWBatchID=%s",
                    dw_batch_id
                )

        return False


# ============================================================
# MAIN
# ============================================================

def main():

    connection = None
    logger = get_logger("DWTransformation")
    log_pipeline_start(logger, DW_PIPELINE)

    print("\n")
    print("=" * 65)
    print("SMART UNIVERSITY DATA WAREHOUSE")
    print("INCREMENTAL DW TRANSFORMATION AND LOADING")
    print("=" * 65)

    try:

        connection = get_connection()

        print("\nSQL Server connection successful.")
        logger.info("SQL SERVER CONNECTION SUCCESSFUL")

        cursor = connection.cursor()

        pending_batches = get_pending_staging_batches(
            cursor
        )

        if not pending_batches:

            print("\nNo pending Staging Batches.")
            print("Data Warehouse is already up to date.")
            log_pipeline_success(logger, DW_PIPELINE)

            return

        successful = 0
        failed = 0

        for staging_batch_id in pending_batches:

            result = process_staging_batch(
                connection,
                staging_batch_id
            )

            if result:

                successful += 1

            else:

                failed += 1

                # Stop processing later batches if one fails.
                # Preserve processing order.

                print("\nStopping because a Staging Batch failed.")
                break

        print("\n")
        print("=" * 65)
        print("INCREMENTAL DW PIPELINE SUMMARY")
        print("=" * 65)

        print("Successful Batches:", successful)
        print("Failed Batches:", failed)

        if failed == 0:

            print("Pipeline Status: Completed")
            log_pipeline_success(logger, DW_PIPELINE)

        else:

            print("Pipeline Status: Failed")
            logger.error(
                "DW PIPELINE FINISHED WITH FAILURES | SuccessfulBatches=%s | FailedBatches=%s",
                successful, failed
            )

        print_final_counts(connection.cursor())
        logger.info(
            "DW PIPELINE SUMMARY | SuccessfulBatches=%s | FailedBatches=%s",
            successful,
            failed
        )

    except Exception as error:

        print("\nMAIN PIPELINE ERROR:")
        print(error)
        log_pipeline_failure(logger, DW_PIPELINE, error)

    finally:

        if connection is not None:
            connection.close()


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":
    main()
