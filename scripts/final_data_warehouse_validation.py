import getpass
import pyodbc
from datetime import datetime

# ============================================================
# SMART UNIVERSITY DATA WAREHOUSE
# FINAL READ-ONLY VALIDATION
# ============================================================

SERVER = "10.211.55.3,1433"
DATABASE = "SmartUniversityDW"
DRIVER = "ODBC Driver 18 for SQL Server"
DW_PIPELINE = "DW_Transformation_Load"

# Expected baseline counts from the project's generated source data.
EXPECTED_COUNTS = {
    "dw.Dim_Department": 20,
    "dw.Dim_Course": 200,
    "dw.Dim_AcademicTerm": 8,
    "dw.Dim_Time": 1089,
    "dw.Fact_Enrollment": 150000,
}

results = []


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


def scalar(cursor, sql, params=()):
    cursor.execute(sql, params)
    row = cursor.fetchone()
    return row[0] if row else 0


def add_result(name, passed, details):
    results.append((name, bool(passed), str(details)))
    label = "PASS" if passed else "FAIL"
    print(f"[{label}] {name}: {details}")


def check_zero(cursor, name, sql):
    value = scalar(cursor, sql)
    add_result(name, value == 0, f"{value:,} issue(s) found")
    return value


def main():
    connection = None
    print("\n" + "=" * 72)
    print("SMART UNIVERSITY DATA WAREHOUSE")
    print("FINAL DATA WAREHOUSE VALIDATION")
    print("READ-ONLY MODE - NO DATA WILL BE CHANGED")
    print("=" * 72)
    print("Started at:", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    try:
        connection = get_connection()
        cursor = connection.cursor()
        print("\nSQL Server connection successful.")

        # --------------------------------------------------------
        # 1. Core table counts
        # --------------------------------------------------------
        print("\n1. CORE TABLE ROW COUNTS")
        table_counts = {}
        for table, expected in EXPECTED_COUNTS.items():
            actual = scalar(cursor, f"SELECT COUNT_BIG(*) FROM {table}")
            table_counts[table] = actual
            add_result(
                f"Row count - {table}",
                actual == expected,
                f"Actual={actual:,}; Expected={expected:,}"
            )

        student_total = scalar(cursor, "SELECT COUNT_BIG(*) FROM dw.Dim_Student")
        student_current = scalar(
            cursor,
            "SELECT COUNT_BIG(*) FROM dw.Dim_Student WHERE IsCurrent = 1"
        )
        add_result(
            "Student dimension baseline present",
            student_total >= 10000 and student_current >= 10000,
            f"Total versions={student_total:,}; Current students={student_current:,} "
            "(incremental SCD2 test versions are intentionally included)"
        )

        # --------------------------------------------------------
        # 2. Dimension business-key uniqueness
        # --------------------------------------------------------
        print("\n2. DIMENSION KEY UNIQUENESS")
        check_zero(cursor, "Duplicate Department IDs", """
            SELECT COUNT(*) FROM (
                SELECT DepartmentID FROM dw.Dim_Department
                GROUP BY DepartmentID HAVING COUNT(*) > 1
            ) q;
        """)
        check_zero(cursor, "Duplicate Course IDs", """
            SELECT COUNT(*) FROM (
                SELECT CourseID FROM dw.Dim_Course
                GROUP BY CourseID HAVING COUNT(*) > 1
            ) q;
        """)
        check_zero(cursor, "Duplicate Academic Year/Semester", """
            SELECT COUNT(*) FROM (
                SELECT AcademicYear, SemesterName
                FROM dw.Dim_AcademicTerm
                GROUP BY AcademicYear, SemesterName
                HAVING COUNT(*) > 1
            ) q;
        """)
        check_zero(cursor, "Duplicate Time FullDate", """
            SELECT COUNT(*) FROM (
                SELECT FullDate FROM dw.Dim_Time
                GROUP BY FullDate HAVING COUNT(*) > 1
            ) q;
        """)

        # --------------------------------------------------------
        # 3. Fact table grain and values
        # --------------------------------------------------------
        print("\n3. FACT TABLE VALIDATION")
        check_zero(cursor, "Duplicate Fact EnrollmentID", """
            SELECT COUNT(*) FROM (
                SELECT EnrollmentID FROM dw.Fact_Enrollment
                GROUP BY EnrollmentID HAVING COUNT(*) > 1
            ) q;
        """)
        check_zero(cursor, "Null Fact EnrollmentID", """
            SELECT COUNT(*) FROM dw.Fact_Enrollment WHERE EnrollmentID IS NULL;
        """)
        check_zero(cursor, "Invalid EnrollmentCount", """
            SELECT COUNT(*) FROM dw.Fact_Enrollment
            WHERE EnrollmentCount IS NULL OR EnrollmentCount <> 1;
        """)
        check_zero(cursor, "Invalid Fact Grades", """
            SELECT COUNT(*) FROM dw.Fact_Enrollment
            WHERE Grade < 0 OR Grade > 100;
        """)
        check_zero(cursor, "Invalid Fact EnrollmentStatus", """
            SELECT COUNT(*) FROM dw.Fact_Enrollment
            WHERE EnrollmentStatus IS NULL
               OR EnrollmentStatus NOT IN ('Completed', 'In Progress', 'Withdrawn');
        """)

        # --------------------------------------------------------
        # 4. Fact-to-dimension referential integrity
        # --------------------------------------------------------
        print("\n4. FACT-TO-DIMENSION REFERENCES")
        orphan_checks = [
            ("Fact rows with missing Student", """
                SELECT COUNT(*) FROM dw.Fact_Enrollment f
                LEFT JOIN dw.Dim_Student d ON d.StudentKey = f.StudentKey
                WHERE d.StudentKey IS NULL;
            """),
            ("Fact rows with missing Course", """
                SELECT COUNT(*) FROM dw.Fact_Enrollment f
                LEFT JOIN dw.Dim_Course d ON d.CourseKey = f.CourseKey
                WHERE d.CourseKey IS NULL;
            """),
            ("Fact rows with missing Department", """
                SELECT COUNT(*) FROM dw.Fact_Enrollment f
                LEFT JOIN dw.Dim_Department d ON d.DepartmentKey = f.DepartmentKey
                WHERE d.DepartmentKey IS NULL;
            """),
            ("Fact rows with missing Time", """
                SELECT COUNT(*) FROM dw.Fact_Enrollment f
                LEFT JOIN dw.Dim_Time d ON d.TimeKey = f.TimeKey
                WHERE d.TimeKey IS NULL;
            """),
            ("Fact rows with missing AcademicTerm", """
                SELECT COUNT(*) FROM dw.Fact_Enrollment f
                LEFT JOIN dw.Dim_AcademicTerm d
                    ON d.AcademicTermKey = f.AcademicTermKey
                WHERE d.AcademicTermKey IS NULL;
            """),
        ]
        for name, sql in orphan_checks:
            check_zero(cursor, name, sql)

        # Verify the five expected Fact foreign keys exist and are enabled/trusted.
        fk_info = cursor.execute("""
            SELECT
                COUNT(*) AS TotalFKs,
                SUM(CASE WHEN is_disabled = 1 THEN 1 ELSE 0 END) AS DisabledFKs,
                SUM(CASE WHEN is_not_trusted = 1 THEN 1 ELSE 0 END) AS UntrustedFKs
            FROM sys.foreign_keys
            WHERE parent_object_id = OBJECT_ID('dw.Fact_Enrollment');
        """).fetchone()
        total_fks = int(fk_info[0] or 0)
        disabled_fks = int(fk_info[1] or 0)
        untrusted_fks = int(fk_info[2] or 0)
        add_result(
            "Fact foreign-key constraints",
            total_fks == 5 and disabled_fks == 0 and untrusted_fks == 0,
            f"Total={total_fks}; Disabled={disabled_fks}; Untrusted={untrusted_fks}; Expected total=5"
        )

        # --------------------------------------------------------
        # 5. SCD Type 2 validation
        # --------------------------------------------------------
        print("\n5. STUDENT SCD TYPE 2 VALIDATION")
        check_zero(cursor, "Students with other than one current version", """
            SELECT COUNT(*) FROM (
                SELECT StudentID
                FROM dw.Dim_Student
                GROUP BY StudentID
                HAVING SUM(CASE WHEN IsCurrent = 1 THEN 1 ELSE 0 END) <> 1
            ) q;
        """)
        check_zero(cursor, "Invalid SCD effective date ranges", """
            SELECT COUNT(*) FROM dw.Dim_Student
            WHERE EffectiveFrom IS NULL
               OR EffectiveTo IS NULL
               OR EffectiveTo <= EffectiveFrom;
        """)
        check_zero(cursor, "Current SCD rows with incorrect EffectiveTo", """
            SELECT COUNT(*) FROM dw.Dim_Student
            WHERE IsCurrent = 1
              AND EffectiveTo <> CONVERT(datetime2(0), '9999-12-31 23:59:59');
        """)
        check_zero(cursor, "Overlapping SCD version date ranges", """
            SELECT COUNT(*)
            FROM dw.Dim_Student a
            INNER JOIN dw.Dim_Student b
                ON a.StudentID = b.StudentID
               AND a.StudentKey < b.StudentKey
               AND a.EffectiveFrom < b.EffectiveTo
               AND b.EffectiveFrom < a.EffectiveTo;
        """)
        check_zero(cursor, "Duplicate SCD version numbers", """
            SELECT COUNT(*) FROM (
                SELECT StudentID, VersionNumber
                FROM dw.Dim_Student
                GROUP BY StudentID, VersionNumber
                HAVING COUNT(*) > 1
            ) q;
        """)
        check_zero(cursor, "Invalid SCD IsCurrent values", """
            SELECT COUNT(*) FROM dw.Dim_Student
            WHERE IsCurrent NOT IN (0, 1) OR IsCurrent IS NULL;
        """)

        # --------------------------------------------------------
        # 6. Time dimension key consistency
        # --------------------------------------------------------
        print("\n6. TIME DIMENSION CONSISTENCY")
        check_zero(cursor, "TimeKey does not match FullDate", """
            SELECT COUNT(*) FROM dw.Dim_Time
            WHERE TimeKey <> (YEAR(FullDate) * 10000
                            + MONTH(FullDate) * 100
                            + DAY(FullDate));
        """)

        # --------------------------------------------------------
        # 7. ETL control and audit integrity
        # --------------------------------------------------------
        print("\n7. ETL CONTROL AND AUDIT")
        check_zero(cursor, "DW batches left Running", """
            SELECT COUNT(*) FROM dbo.ETL_Batch
            WHERE PipelineName = 'DW_Transformation_Load'
              AND BatchStatus = 'Running';
        """)
        check_zero(cursor, "Data Lineage rows without an ETL batch", """
            SELECT COUNT(*) FROM dbo.Data_Lineage l
            LEFT JOIN dbo.ETL_Batch b ON b.BatchID = l.BatchID
            WHERE b.BatchID IS NULL;
        """)
        check_zero(cursor, "Duplicate Data Lineage mappings", """
            SELECT COUNT(*) FROM (
                SELECT BatchID, SourceFile, SourceRowID, TargetSchema, TargetTable
                FROM dbo.Data_Lineage
                GROUP BY BatchID, SourceFile, SourceRowID, TargetSchema, TargetTable
                HAVING COUNT(*) > 1
            ) q;
        """)

        error_count = scalar(cursor, "SELECT COUNT_BIG(*) FROM dbo.ETL_ErrorLog")
        failed_batches = scalar(cursor, """
            SELECT COUNT_BIG(*) FROM dbo.ETL_Batch
            WHERE PipelineName = 'DW_Transformation_Load'
              AND BatchStatus = 'Failed';
        """)
        print(f"[INFO] Historical ETL error-log records: {error_count:,}")
        print(f"[INFO] Historical failed DW batches: {failed_batches:,}")
        print("[INFO] Historical failed batches are retained for audit and are not treated as current pipeline failures.")

        # --------------------------------------------------------
        # 8. Verify known test data cleanup
        # --------------------------------------------------------
        print("\n8. TEST DATA CLEANUP")
        check_zero(cursor, "Known test departments remaining in DW", """
            SELECT COUNT(*) FROM dw.Dim_Department
            WHERE DepartmentID IN (
                'DPT_ETL_ERROR_TEST_20261211',
                'DPT_TXN_RECOVERY_20261211'
            );
        """)
        check_zero(cursor, "Known test department staging rows remaining", """
            SELECT COUNT(*) FROM stg.Department
            WHERE SourceDepartmentID IN (
                'DPT_ETL_ERROR_TEST_20261211',
                'DPT_TXN_RECOVERY_20261211'
            );
        """)

        # --------------------------------------------------------
        # Final summary
        # --------------------------------------------------------
        print("\n" + "=" * 72)
        print("FINAL VALIDATION SUMMARY")
        print("=" * 72)
        passed = sum(1 for _, ok, _ in results if ok)
        failed = sum(1 for _, ok, _ in results if not ok)
        print(f"Checks Passed: {passed}")
        print(f"Checks Failed: {failed}")
        print(f"Total Checks:  {len(results)}")

        if failed == 0:
            print("\nRESULT: ALL FINAL DATA WAREHOUSE CHECKS PASSED")
        else:
            print("\nRESULT: VALIDATION COMPLETED WITH FAILURES")
            print("Review the [FAIL] items above before declaring the DW fully validated.")
        print("=" * 72)

        cursor.close()
        return failed == 0

    except Exception as error:
        print("\nVALIDATION COULD NOT COMPLETE:")
        print(error)
        return False

    finally:
        if connection is not None:
            connection.close()


if __name__ == "__main__":
    success = main()
    raise SystemExit(0 if success else 1)
