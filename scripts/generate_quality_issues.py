
import csv
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SOURCE_DIR = BASE_DIR / "data" / "sources"
OUTPUT_DIR = BASE_DIR / "data" / "test_data" / "quality_issues"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# -------------------------------------------------
# Load clean source records
# -------------------------------------------------

with open(SOURCE_DIR / "students.csv", encoding="utf-8-sig") as f:
    students = list(csv.DictReader(f))

with open(SOURCE_DIR / "courses.csv", encoding="utf-8-sig") as f:
    courses = list(csv.DictReader(f))

with open(SOURCE_DIR / "enrollments.json", encoding="utf-8") as f:
    enrollments = json.load(f)

# Use a small sample for controlled testing.
test_students = [dict(row) for row in students[:10]]
test_courses = [dict(row) for row in courses[:10]]
test_enrollments = [dict(row) for row in enrollments[:10]]

# -------------------------------------------------
# Create intentional quality issues
# -------------------------------------------------

# 1. Duplicate student record
test_students.append(dict(test_students[0]))

# 2. Missing student email
test_students[1]["Email"] = ""

# 3. Invalid birth date
test_students[2]["DateOfBirth"] = "not-a-date"

# 4. Whitespace in student name
test_students[3]["FirstName"] = "   " + test_students[3]["FirstName"] + "   "

# 5. Invalid grade
test_enrollments[0]["Grade"] = 125

# 6. Invalid student foreign key
test_enrollments[1]["SourceStudentID"] = "STU999999"

# 7. Invalid enrollment date
test_enrollments[2]["EnrollmentDate"] = "invalid-date"

# 8. Invalid enrollment status
test_enrollments[3]["EnrollmentStatus"] = "Unknown Status"

# 9. Duplicate enrollment record
test_enrollments.append(dict(test_enrollments[4]))

# -------------------------------------------------
# Save test files
# -------------------------------------------------

def save_csv(path, records):
    if not records:
        return

    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=records[0].keys())
        writer.writeheader()
        writer.writerows(records)


save_csv(OUTPUT_DIR / "students_quality_test.csv", test_students)
save_csv(OUTPUT_DIR / "courses_quality_test.csv", test_courses)

with open(OUTPUT_DIR / "enrollments_quality_test.json", "w", encoding="utf-8") as f:
    json.dump(test_enrollments, f, ensure_ascii=False, indent=2)

print("=" * 50)
print("QUALITY TEST DATA GENERATED")
print("=" * 50)

print(f"Student test records: {len(test_students)}")
print(f"Course test records: {len(test_courses)}")
print(f"Enrollment test records: {len(test_enrollments)}")

print("\nIntentional issues:")
print("1. Duplicate student")
print("2. Missing email")
print("3. Invalid birth date")
print("4. Extra whitespace")
print("5. Grade above 100")
print("6. Invalid student reference")
print("7. Invalid enrollment date")
print("8. Invalid enrollment status")
print("9. Duplicate enrollment")

print(f"\nOutput directory: {OUTPUT_DIR}")
