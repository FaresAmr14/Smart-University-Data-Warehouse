from pathlib import Path

import pandas as pd
import streamlit as st


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIR = PROJECT_ROOT / "data" / "sources"


@st.cache_data(show_spinner="Loading synthetic university data...")
def load_demo_data():
    """Build the public dashboard dataset from the project's synthetic sources."""
    enrollments_path = SOURCE_DIR / "enrollments.json"
    courses_path = SOURCE_DIR / "courses.csv"
    departments_path = SOURCE_DIR / "departments.json"

    required_files = [enrollments_path, courses_path, departments_path]
    missing_files = [path.name for path in required_files if not path.exists()]
    if missing_files:
        raise FileNotFoundError(
            "Missing demo data files: " + ", ".join(missing_files)
        )

    enrollments = pd.read_json(enrollments_path)
    courses = pd.read_csv(courses_path, encoding="utf-8-sig")
    departments = pd.read_json(departments_path)

    dataframe = enrollments.merge(
        courses,
        on="SourceCourseID",
        how="left",
        validate="many_to_one",
    ).merge(
        departments,
        on="SourceDepartmentID",
        how="left",
        validate="many_to_one",
    )

    dataframe = dataframe.rename(
        columns={
            "SourceEnrollmentID": "EnrollmentID",
            "SourceStudentID": "StudentID",
            "SourceCourseID": "CourseID",
            "SourceDepartmentID": "DepartmentID",
        }
    )

    dataframe["EnrollmentDate"] = pd.to_datetime(
        dataframe["EnrollmentDate"],
        errors="coerce",
    )
    dataframe["Grade"] = pd.to_numeric(
        dataframe["Grade"],
        errors="coerce",
    )
    dataframe["CreditHours"] = pd.to_numeric(
        dataframe["CreditHours"],
        errors="coerce",
    )
    dataframe["Year"] = dataframe["EnrollmentDate"].dt.year
    dataframe["Month"] = dataframe["EnrollmentDate"].dt.month
    dataframe["MonthName"] = dataframe["EnrollmentDate"].dt.month_name()

    return dataframe
