
import csv
import json
from pathlib import Path
from collections import Counter

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "sources"

print("=" * 55)
print("SMART UNIVERSITY DATA VALIDATION")
print("=" * 55)

# -------------------------------------------------
# 1. Load source files
# -------------------------------------------------

with open(DATA_DIR / "students.csv", encoding="utf-8-sig") as f:
    students = list(csv.DictReader(f))

with open(DATA_DIR / "courses.csv", encoding="utf-8-sig") as f:
    courses = list(csv.DictReader(f))

with open(DATA_DIR / "departments.json", encoding="utf-8") as f:
    departments = json.load(f)

with open(DATA_DIR / "enrollments.json", encoding="utf-8") as f:
    enrollments = json.load(f)

# -------------------------------------------------
# 2. Build reference ID sets
# -------------------------------------------------

student_ids = {s["SourceStudentID"] for s in students}
course_ids = {c["SourceCourseID"] for c in courses}
department_ids = {
    d["SourceDepartmentID"] for d in departments
}

# -------------------------------------------------
# 3. Check expected record counts
# -------------------------------------------------

print("\n1. RECORD COUNTS")

expected_counts = {
    "Students": (len(students), 10000),
    "Courses": (len(courses), 200),
    "Departments": (len(departments), 20),
    "Enrollments": (len(enrollments), 150000)
}

for name, (actual, expected) in expected_counts.items():
    status = "PASS" if actual == expected else "FAIL"
    print(f"{name}: {actual:,} / {expected:,} [{status}]")

# -------------------------------------------------
# 4. Check duplicate primary source IDs
# -------------------------------------------------

print("\n2. DUPLICATE ID CHECKS")

def duplicate_count(values):
    counts = Counter(values)
    return sum(1 for count in counts.values() if count > 1)

duplicate_results = {
    "Student IDs": duplicate_count(
        s["SourceStudentID"] for s in students
    ),
    "Course IDs": duplicate_count(
        c["SourceCourseID"] for c in courses
    ),
    "Department IDs": duplicate_count(
        d["SourceDepartmentID"] for d in departments
    ),
    "Enrollment IDs": duplicate_count(
        e["SourceEnrollmentID"] for e in enrollments
    )
}

for name, count in duplicate_results.items():
    status = "PASS" if count == 0 else "FAIL"
    print(f"{name}: {count} duplicates [{status}]")

# -------------------------------------------------
# 5. Check foreign key relationships
# -------------------------------------------------

print("\n3. FOREIGN KEY CHECKS")

invalid_students = 0
invalid_courses = 0
invalid_departments = 0

for enrollment in enrollments:

    if enrollment["SourceStudentID"] not in student_ids:
        invalid_students += 1

    if enrollment["SourceCourseID"] not in course_ids:
        invalid_courses += 1

    if enrollment["SourceDepartmentID"] not in department_ids:
        invalid_departments += 1

foreign_key_results = {
    "Invalid Student References": invalid_students,
    "Invalid Course References": invalid_courses,
    "Invalid Department References": invalid_departments
}

for name, count in foreign_key_results.items():
    status = "PASS" if count == 0 else "FAIL"
    print(f"{name}: {count} [{status}]")

# -------------------------------------------------
# 6. Check duplicate enrollments
# -------------------------------------------------

print("\n4. ENROLLMENT COMBINATION CHECK")

combinations = [
    (
        e["SourceStudentID"],
        e["SourceCourseID"],
        e["AcademicYear"],
        e["SemesterName"]
    )
    for e in enrollments
]

duplicate_combinations = (
    len(combinations) - len(set(combinations))
)

status = "PASS" if duplicate_combinations == 0 else "FAIL"

print(
    f"Duplicate student-course-term combinations: "
    f"{duplicate_combinations} [{status}]"
)

# -------------------------------------------------
# 7. Check grades and statuses
# -------------------------------------------------

print("\n5. GRADE AND STATUS CHECKS")

invalid_grades = 0
invalid_statuses = 0
invalid_completed_grades = 0

allowed_statuses = {
    "Completed",
    "In Progress",
    "Withdrawn"
}

for enrollment in enrollments:

    grade = enrollment["Grade"]
    status = enrollment["EnrollmentStatus"]

    if grade is not None and not (0 <= grade <= 100):
        invalid_grades += 1

    if status not in allowed_statuses:
        invalid_statuses += 1

    if status == "Completed" and grade is None:
        invalid_completed_grades += 1

print(f"Invalid Grades: {invalid_grades}")
print(f"Invalid Statuses: {invalid_statuses}")
print(f"Completed Without Grade: {invalid_completed_grades}")

# -------------------------------------------------
# 8. Check academic terms
# -------------------------------------------------

print("\n6. ACADEMIC TERMS")

terms = {
    (e["AcademicYear"], e["SemesterName"])
    for e in enrollments
}

print(f"Unique Academic Terms: {len(terms)}")

for year, semester in sorted(terms):
    print(f"- {year} / {semester}")

# -------------------------------------------------
# 9. Final summary
# -------------------------------------------------

print("\n" + "=" * 55)

all_checks_passed = (
    all(actual == expected
        for actual, expected in expected_counts.values())
    and all(count == 0 for count in duplicate_results.values())
    and all(count == 0 for count in foreign_key_results.values())
    and duplicate_combinations == 0
    and invalid_grades == 0
    and invalid_statuses == 0
    and invalid_completed_grades == 0
    and len(terms) == 8
)

if all_checks_passed:
    print("RESULT: ALL VALIDATION CHECKS PASSED")
else:
    print("RESULT: SOME VALIDATION CHECKS FAILED")

print("=" * 55)
