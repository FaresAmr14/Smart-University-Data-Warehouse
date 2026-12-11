
import csv
import json
from pathlib import Path
from collections import Counter
from datetime import date

BASE_DIR = Path(__file__).resolve().parent.parent

TEST_DIR = BASE_DIR / "data" / "test_data" / "quality_issues"

print("=" * 60)
print("DATA QUALITY ISSUE DETECTION")
print("=" * 60)

# -------------------------------------------------
# Load test files
# -------------------------------------------------

with open(TEST_DIR / "students_quality_test.csv",
          encoding="utf-8-sig") as f:
    students = list(csv.DictReader(f))

with open(TEST_DIR / "enrollments_quality_test.json",
          encoding="utf-8") as f:
    enrollments = json.load(f)

errors = Counter()
warnings = Counter()

# -------------------------------------------------
# 1. Duplicate student IDs
# -------------------------------------------------

student_ids = [s["SourceStudentID"] for s in students]

duplicate_students = [
    student_id
    for student_id, count in Counter(student_ids).items()
    if count > 1
]

errors["Duplicate Student"] = len(duplicate_students)

# -------------------------------------------------
# 2. Student validation
# -------------------------------------------------

for student in students:

    if not student["Email"].strip():
        errors["Missing Email"] += 1

    try:
        date.fromisoformat(student["DateOfBirth"])
    except ValueError:
        errors["Invalid Birth Date"] += 1

    if student["FirstName"] != student["FirstName"].strip():
        warnings["Extra Whitespace"] += 1

# -------------------------------------------------
# 3. Enrollment validation
# -------------------------------------------------

# Load all original student IDs for accurate
# foreign key validation.

SOURCE_DIR = BASE_DIR / "data" / "sources"

with open(SOURCE_DIR / "students.csv",
          encoding="utf-8-sig") as f:

    all_students = list(csv.DictReader(f))

valid_student_ids = {
    s["SourceStudentID"] for s in all_students
}

enrollment_ids = [
    e["SourceEnrollmentID"] for e in enrollments
]

duplicate_enrollments = [
    enrollment_id
    for enrollment_id, count in Counter(enrollment_ids).items()
    if count > 1
]

errors["Duplicate Enrollment"] = len(duplicate_enrollments)

allowed_statuses = {
    "Completed",
    "In Progress",
    "Withdrawn"
}

for enrollment in enrollments:

    # Invalid grade
    grade = enrollment["Grade"]

    if grade is not None:
        try:
            if not 0 <= float(grade) <= 100:
                errors["Invalid Grade"] += 1
        except (ValueError, TypeError):
            errors["Invalid Grade"] += 1

    # Invalid student reference
    if enrollment["SourceStudentID"] not in valid_student_ids:
        errors["Invalid Student Reference"] += 1

    # Invalid enrollment date
    try:
        date.fromisoformat(enrollment["EnrollmentDate"])
    except ValueError:
        errors["Invalid Enrollment Date"] += 1

    # Invalid status
    if enrollment["EnrollmentStatus"] not in allowed_statuses:
        errors["Invalid Enrollment Status"] += 1


# -------------------------------------------------
# 4. Print report and save CSV
# -------------------------------------------------

print("\nERROR REPORT")

for issue, count in sorted(errors.items()):
    if count > 0:
        print(f"[ERROR] {issue}: {count}")

print("\nWARNING REPORT")

for issue, count in sorted(warnings.items()):
    if count > 0:
        print(f"[WARNING] {issue}: {count}")

print("\n" + "=" * 60)

total_errors = sum(errors.values())
total_warnings = sum(warnings.values())

print(f"Total detected errors: {total_errors}")
print(f"Total detected warnings: {total_warnings}")

print("=" * 60)

# -------------------------------------------------
# 5. Export Data Quality Report
# -------------------------------------------------

report_file = TEST_DIR / "data_quality_report.csv"

with open(report_file, "w", newline="", encoding="utf-8-sig") as f:

    writer = csv.writer(f)

    writer.writerow([
        "Issue",
        "Severity",
        "Count"
    ])

    for issue, count in sorted(errors.items()):
        if count > 0:
            writer.writerow([
                issue,
                "ERROR",
                count
            ])

    for issue, count in sorted(warnings.items()):
        if count > 0:
            writer.writerow([
                issue,
                "WARNING",
                count
            ])

print(f"\nData Quality Report saved to:")
print(report_file)
