import streamlit as st
import pandas as pd
import plotly.express as px

from database import load_analytics_data


# ==========================================================
# PAGE CONFIGURATION
# ==========================================================

st.set_page_config(
    page_title="Smart University Analytics",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==========================================================
# CUSTOM STYLE
# ==========================================================

st.markdown("""
<style>
    .main {
        background-color: #F7F9FC;
    }

    [data-testid="stMetric"] {
        background-color: white;
        border: 1px solid #E5E7EB;
        padding: 18px;
        border-radius: 12px;
    }

    h1, h2, h3 {
        color: #17365D;
    }
</style>
""", unsafe_allow_html=True)


# ==========================================================
# HEADER
# ==========================================================

st.title("🎓 Smart University Analytics Dashboard")

st.markdown(
    "Interactive analytics powered by "
    "**SQL Server Data Warehouse**."
)

st.caption(
    "Data Source: SmartUniversityDW | "
    "Schema: dbo | View: vw_Enrollment_Analytics"
)

st.divider()


# ==========================================================
# DATABASE CONNECTION
# ==========================================================

if "analytics_df" not in st.session_state:
    st.session_state.analytics_df = None

with st.sidebar:
    st.header("Database Connection")

    st.caption(
        "Connect directly to the university "
        "Data Warehouse."
    )

    with st.form("database_connection"):
        password = st.text_input(
            "SQL Server Password",
            type="password",
            help="Password is used for this connection only."
        )

        connect_button = st.form_submit_button(
            "Connect to SQL Server",
            width="stretch"
        )

    if connect_button:
        if not password:
            st.warning("Please enter the SQL Server password.")
        else:
            with st.spinner("Connecting and loading analytics data..."):
                try:
                    dataframe = load_analytics_data(password)

                    st.session_state.analytics_df = dataframe

                    st.success(
                        f"Connected successfully. "
                        f"{len(dataframe):,} rows loaded."
                    )

                except Exception as error:
                    st.error("Database connection or query failed.")
                    st.exception(error)

    if st.session_state.analytics_df is not None:
        st.success("Database connected")
        st.caption(
            f"{len(st.session_state.analytics_df):,} "
            "records loaded"
        )

        if st.button("Disconnect / Clear Data", width="stretch"):
            st.session_state.analytics_df = None
            st.rerun()


# ==========================================================
# CONNECTION CHECK
# ==========================================================

if st.session_state.analytics_df is None:
    st.info(
        "Connect to SQL Server from the sidebar "
        "to load the dashboard."
    )

    st.markdown("""
    ### Dashboard Features

    - Enrollment KPIs
    - Enrollment status analysis
    - Department performance
    - Course performance
    - Academic term analysis
    - Monthly enrollment trends
    - Interactive filters
    - CSV export
    """)

    st.stop()


df = st.session_state.analytics_df.copy()


# ==========================================================
# DATA PREPARATION
# ==========================================================

df["AcademicYear"] = df["AcademicYear"].astype(str)
df["DepartmentName"] = df["DepartmentName"].fillna("Unknown")
df["CourseName"] = df["CourseName"].fillna("Unknown")
df["EnrollmentStatus"] = df["EnrollmentStatus"].fillna("Unknown")

df["EnrollmentDate"] = pd.to_datetime(
    df["EnrollmentDate"],
    errors="coerce"
)


# ==========================================================
# SIDEBAR FILTERS
# ==========================================================

def reset_dashboard_filters():
    st.session_state["filter_year"] = "All"
    st.session_state["filter_department"] = "All"
    st.session_state["filter_course"] = "All"
    st.session_state["filter_status"] = "All"


with st.sidebar:
    st.divider()
    st.header("Dashboard Filters")

    academic_years = ["All"] + sorted(
        df["AcademicYear"].dropna().unique().tolist()
    )
    departments = ["All"] + sorted(
        df["DepartmentName"].unique().tolist()
    )
    courses = ["All"] + sorted(
        df["CourseName"].unique().tolist()
    )
    statuses = ["All"] + sorted(
        df["EnrollmentStatus"].unique().tolist()
    )

    selected_year = st.selectbox(
        "Academic Year", academic_years, key="filter_year"
    )
    selected_department = st.selectbox(
        "Department", departments, key="filter_department"
    )
    selected_course = st.selectbox(
        "Course", courses, key="filter_course"
    )
    selected_status = st.selectbox(
        "Enrollment Status", statuses, key="filter_status"
    )

    st.button(
        "Reset Filters",
        use_container_width=True,
        on_click=reset_dashboard_filters
    )

filtered = df.copy()

if selected_year != "All":
    filtered = filtered[
        filtered["AcademicYear"] == selected_year
    ]

if selected_department != "All":
    filtered = filtered[
        filtered["DepartmentName"] == selected_department
    ]

if selected_course != "All":
    filtered = filtered[
        filtered["CourseName"] == selected_course
    ]

if selected_status != "All":
    filtered = filtered[
        filtered["EnrollmentStatus"] == selected_status
    ]


if filtered.empty:
    st.warning("No records match the selected filters.")
    st.stop()


# ==========================================================
# KPI CALCULATIONS
# ==========================================================

total_enrollments = len(filtered)

unique_students = filtered["StudentID"].nunique()

active_courses = filtered["CourseID"].nunique()

active_departments = filtered["DepartmentID"].nunique()

completed = (
    filtered["EnrollmentStatus"] == "Completed"
).sum()

in_progress = (
    filtered["EnrollmentStatus"] == "In Progress"
).sum()

withdrawn = (
    filtered["EnrollmentStatus"] == "Withdrawn"
).sum()

average_grade = filtered["Grade"].mean()

completion_rate = (
    completed / total_enrollments * 100
)

withdrawal_rate = (
    withdrawn / total_enrollments * 100
)


# ==========================================================
# KPI CARDS
# ==========================================================

st.header("Key Performance Indicators")

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Total Enrollments",
    f"{total_enrollments:,}"
)

col2.metric(
    "Unique Students",
    f"{unique_students:,}"
)

col3.metric(
    "Average Grade",
    f"{average_grade:.2f}" if pd.notna(average_grade) else "N/A"
)

col4.metric(
    "Completion Rate",
    f"{completion_rate:.2f}%"
)

col5, col6, col7, col8 = st.columns(4)

col5.metric("Active Courses", f"{active_courses:,}")
col6.metric("Active Departments", f"{active_departments:,}")
col7.metric("In Progress", f"{in_progress:,}")
col8.metric("Withdrawal Rate", f"{withdrawal_rate:.2f}%")

st.divider()


# ==========================================================
# ENROLLMENT STATUS
# ==========================================================

st.header("Enrollment Status Analysis")

status_data = (
    filtered.groupby("EnrollmentStatus")
    .size()
    .reset_index(name="TotalEnrollments")
)

status_col, grade_col = st.columns(2)

with status_col:
    fig_status = px.pie(
        status_data,
        names="EnrollmentStatus",
        values="TotalEnrollments",
        hole=0.48,
        title="Enrollment Status Distribution"
    )

    fig_status.update_traces(
        textposition="inside",
        textinfo="percent+label"
    )

    st.plotly_chart(
        fig_status,
        width="stretch"
    )

with grade_col:
    graded_data = filtered.dropna(subset=["Grade"])

    fig_grade = px.histogram(
        graded_data,
        x="Grade",
        nbins=20,
        title="Grade Distribution",
        labels={"Grade": "Grade"}
    )

    st.plotly_chart(
        fig_grade,
        width="stretch"
    )


# ==========================================================
# DEPARTMENT ANALYSIS
# ==========================================================

st.divider()
st.header("Department Performance")

department_data = (
    filtered.groupby("DepartmentName")
    .agg(
        TotalEnrollments=("EnrollmentID", "count"),
        AverageGrade=("Grade", "mean"),
        UniqueStudents=("StudentID", "nunique")
    )
    .reset_index()
    .sort_values("TotalEnrollments", ascending=False)
)

department_col1, department_col2 = st.columns(2)

with department_col1:
    fig_department = px.bar(
        department_data,
        x="DepartmentName",
        y="TotalEnrollments",
        title="Enrollments by Department",
        labels={
            "DepartmentName": "Department",
            "TotalEnrollments": "Enrollments"
        }
    )

    fig_department.update_layout(
        xaxis_tickangle=-35
    )

    st.plotly_chart(
        fig_department,
        width="stretch"
    )

with department_col2:
    fig_department_grade = px.bar(
        department_data.sort_values(
            "AverageGrade",
            ascending=False
        ),
        x="DepartmentName",
        y="AverageGrade",
        title="Average Grade by Department"
    )

    fig_department_grade.update_layout(
        xaxis_tickangle=-35
    )

    st.plotly_chart(
        fig_department_grade,
        width="stretch"
    )


# ==========================================================
# COURSE ANALYSIS
# ==========================================================

st.divider()
st.header("Course Performance")

course_data = (
    filtered.groupby("CourseName")
    .agg(
        TotalEnrollments=("EnrollmentID", "count"),
        AverageGrade=("Grade", "mean"),
        UniqueStudents=("StudentID", "nunique")
    )
    .reset_index()
)

top_courses = course_data.sort_values(
    "TotalEnrollments",
    ascending=False
).head(10)

fig_courses = px.bar(
    top_courses.sort_values("TotalEnrollments"),
    x="TotalEnrollments",
    y="CourseName",
    orientation="h",
    title="Top 10 Courses by Enrollment"
)

st.plotly_chart(
    fig_courses,
    width="stretch"
)


# ==========================================================
# ACADEMIC TERM ANALYSIS
# ==========================================================

st.divider()
st.header("Academic Term Analysis")

term_data = (
    filtered.groupby(
        ["AcademicYear", "SemesterName"],
        dropna=False
    )
    .agg(
        TotalEnrollments=("EnrollmentID", "count"),
        AverageGrade=("Grade", "mean"),
        UniqueStudents=("StudentID", "nunique")
    )
    .reset_index()
)

term_data["AcademicPeriod"] = (
    term_data["AcademicYear"]
    + " - "
    + term_data["SemesterName"]
)

fig_term = px.bar(
    term_data,
    x="AcademicPeriod",
    y="TotalEnrollments",
    color="SemesterName",
    title="Enrollments by Academic Term",
    barmode="group"
)

st.plotly_chart(
    fig_term,
    width="stretch"
)


# ==========================================================
# MONTHLY TREND
# ==========================================================

st.divider()
st.header("Monthly Enrollment Trends")

monthly_data = (
    filtered.dropna(subset=["EnrollmentDate"])
    .groupby(
        ["Year", "Month", "MonthName"],
        dropna=False
    )
    .agg(
        TotalEnrollments=("EnrollmentID", "count")
    )
    .reset_index()
    .sort_values(["Year", "Month"])
)

if not monthly_data.empty:
    monthly_data["Period"] = (
        monthly_data["Year"].astype(int).astype(str)
        + "-"
        + monthly_data["Month"].astype(int).astype(str).str.zfill(2)
    )

    fig_monthly = px.line(
        monthly_data,
        x="Period",
        y="TotalEnrollments",
        markers=True,
        title="Monthly Enrollment Trend"
    )

    st.plotly_chart(
        fig_monthly,
        width="stretch"
    )
else:
    st.info("No date information available for this selection.")


# ==========================================================
# DATA TABLE
# ==========================================================

st.divider()
st.header("Enrollment Data Explorer")

st.caption(
    f"Showing {len(filtered):,} records after applying filters."
)

display_columns = [
    "EnrollmentID",
    "StudentID",
    "CourseName",
    "DepartmentName",
    "AcademicYear",
    "SemesterName",
    "EnrollmentDate",
    "Grade",
    "EnrollmentStatus"
]

st.dataframe(
    filtered[display_columns],
    width="stretch",
    hide_index=True
)


# ==========================================================
# CSV EXPORT
# ==========================================================

csv_data = filtered.to_csv(
    index=False
).encode("utf-8-sig")

st.download_button(
    label="Download Filtered Data as CSV",
    data=csv_data,
    file_name="university_analytics.csv",
    mime="text/csv",
    width="stretch"
)


# ==========================================================
# FOOTER
# ==========================================================

st.divider()

st.caption(
    "Smart University Data Warehouse | "
    "Analytics & Business Intelligence"
)
