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
