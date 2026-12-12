import pyodbc
import pandas as pd

SERVER = "10.211.55.3,1433"
DATABASE = "SmartUniversityDW"
DRIVER = "ODBC Driver 18 for SQL Server"


def get_connection(password):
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


def load_analytics_data(password):
    sql = """
        SELECT
            EnrollmentID,
            StudentID,
            FirstName,
            LastName,
            Gender,
            StudentVersion,
            CourseID,
            CourseName,
            CreditHours,
            CourseLevel,
            DepartmentID,
            DepartmentName,
            FacultyName,
            AcademicYear,
            SemesterName,
            EnrollmentDate,
            MonthName,
            Month,
            Quarter,
            Year,
            EnrollmentCount,
            Grade,
            EnrollmentStatus
        FROM dbo.vw_Enrollment_Analytics
    """

    connection = get_connection(password)

    try:
        dataframe = pd.read_sql_query(sql, connection)
        return dataframe
    finally:
        connection.close()
