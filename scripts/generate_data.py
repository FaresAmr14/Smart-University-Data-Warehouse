
import csv
import json
import random
from datetime import date, timedelta
from pathlib import Path

# =====================================================
# 1. Configuration
# =====================================================

random.seed(42)

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "data" / "sources"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

NUMBER_OF_STUDENTS = 10_000
NUMBER_OF_COURSES = 200
NUMBER_OF_ENROLLMENTS = 150_000

SOURCE_SYSTEM = "SyntheticSIS"

# =====================================================
# 2. Reference data
# =====================================================

first_names = [
    "Ahmed", "Mohamed", "Omar", "Youssef", "Ali",
    "Mahmoud", "Amr", "Khaled", "Mostafa", "Hassan",
    "Mariam", "Nour", "Salma", "Hana", "Farida",
    "Malak", "Aya", "Habiba", "Nada", "Laila"
]

last_names = [
    "Mohamed", "Ahmed", "Hassan", "Mahmoud", "Ibrahim",
    "Ali", "Mostafa", "Abdelrahman", "Khalil", "Sayed",
    "Azmy", "Fathy", "Samir", "Youssef", "Nasser"
]

departments_info = [
    ("Computer Science", "Faculty of Computing and AI"),
    ("Artificial Intelligence", "Faculty of Computing and AI"),
    ("Information Systems", "Faculty of Computing and AI"),
    ("Cybersecurity", "Faculty of Computing and AI"),
    ("Data Science", "Faculty of Computing and AI"),
    ("Electrical Engineering", "Faculty of Engineering"),
    ("Mechanical Engineering", "Faculty of Engineering"),
    ("Civil Engineering", "Faculty of Engineering"),
    ("Architecture", "Faculty of Engineering"),
    ("Business Administration", "Faculty of Business"),
    ("Accounting", "Faculty of Business"),
    ("Economics", "Faculty of Business"),
    ("Marketing", "Faculty of Business"),
    ("Pharmacy", "Faculty of Pharmacy"),
    ("Clinical Pharmacy", "Faculty of Pharmacy"),
    ("Medicine", "Faculty of Medicine"),
    ("Dentistry", "Faculty of Dentistry"),
    ("Law", "Faculty of Law"),
    ("Languages", "Faculty of Languages"),
    ("Mass Communication", "Faculty of Media")
]

course_topics = [
    "Introduction to",
    "Fundamentals of",
    "Advanced",
    "Applied",
    "Principles of",
    "Practical",
    "Research in",
    "Modern",
    "Professional",
    "Special Topics in"
]

# =====================================================
# 3. Generate departments
# =====================================================

departments = []

for index, (department_name, faculty_name) in enumerate(
    departments_info, start=1
):
    departments.append({
        "SourceDepartmentID": f"DPT{index:03d}",
        "DepartmentName": department_name,
        "FacultyName": faculty_name
    })

departments_file = OUTPUT_DIR / "departments.json"

with open(departments_file, "w", encoding="utf-8") as file:
    json.dump(departments, file, ensure_ascii=False, indent=2)

print(f"Departments generated: {len(departments)}")

# =====================================================
# 4. Generate students
# =====================================================

students_file = OUTPUT_DIR / "students.csv"

with open(students_file, "w", newline="", encoding="utf-8-sig") as file:

    fieldnames = [
        "SourceStudentID",
        "FirstName",
        "LastName",
        "Gender",
        "DateOfBirth",
        "Email"
    ]

    writer = csv.DictWriter(file, fieldnames=fieldnames)
    writer.writeheader()

    for index in range(1, NUMBER_OF_STUDENTS + 1):

        first_name = random.choice(first_names)
        last_name = random.choice(last_names)

        birth_date = date(
            random.randint(2000, 2006),
            random.randint(1, 12),
            random.randint(1, 28)
        )

        student_id = f"STU{index:06d}"

        writer.writerow({
            "SourceStudentID": student_id,
            "FirstName": first_name,
            "LastName": last_name,
            "Gender": random.choice(["Male", "Female"]),
            "DateOfBirth": birth_date.isoformat(),
            "Email": f"{student_id.lower()}@university.edu"
        })

print(f"Students generated: {NUMBER_OF_STUDENTS}")

# =====================================================
# 5. Generate courses
# =====================================================

courses_file = OUTPUT_DIR / "courses.csv"
courses = []

with open(courses_file, "w", newline="", encoding="utf-8-sig") as file:

    fieldnames = [
        "SourceCourseID",
        "CourseName",
        "CreditHours",
        "CourseLevel"
    ]

    writer = csv.DictWriter(file, fieldnames=fieldnames)
    writer.writeheader()

    course_number = 1

    for department in departments:

        department_name = department["DepartmentName"]

        for _ in range(10):

            course_id = f"CRS{course_number:04d}"

            topic = random.choice(course_topics)

            course_name = f"{topic} {department_name}"

            credit_hours = random.choice([2, 3, 3, 3, 4])

            course_level = random.randint(1, 4)

            course = {
                "SourceCourseID": course_id,
                "CourseName": course_name,
                "CreditHours": str(credit_hours),
                "CourseLevel": f"Level {course_level}",
                "SourceDepartmentID": department["SourceDepartmentID"]
            }

            courses.append(course)

            writer.writerow({
                key: course[key]
                for key in fieldnames
            })

            course_number += 1

print(f"Courses generated: {len(courses)}")

# =====================================================
# 6. Define academic terms
# =====================================================

academic_terms = [
    ("2022/2023", "Fall", date(2022, 9, 1), date(2023, 1, 15)),
    ("2022/2023", "Spring", date(2023, 2, 1), date(2023, 6, 15)),
    ("2023/2024", "Fall", date(2023, 9, 1), date(2024, 1, 15)),
    ("2023/2024", "Spring", date(2024, 2, 1), date(2024, 6, 15)),
    ("2024/2025", "Fall", date(2024, 9, 1), date(2025, 1, 15)),
    ("2024/2025", "Spring", date(2025, 2, 1), date(2025, 6, 15)),
    ("2025/2026", "Fall", date(2025, 9, 1), date(2026, 1, 15)),
    ("2025/2026", "Spring", date(2026, 2, 1), date(2026, 6, 15))
]

# =====================================================
# 7. Generate enrollments
# =====================================================

enrollments_file = OUTPUT_DIR / "enrollments.json"

student_ids = [
    f"STU{index:06d}"
    for index in range(1, NUMBER_OF_STUDENTS + 1)
]

used_combinations = set()

with open(enrollments_file, "w", encoding="utf-8") as file:

    file.write("[\n")

    for index in range(1, NUMBER_OF_ENROLLMENTS + 1):

        # Ensure a student does not enroll in the same
        # course twice during the same academic term.
        while True:

            student_id = random.choice(student_ids)
            course = random.choice(courses)
            term = random.choice(academic_terms)

            academic_year, semester, start_date, end_date = term

            combination = (
                student_id,
                course["SourceCourseID"],
                academic_year,
                semester
            )

            if combination not in used_combinations:
                used_combinations.add(combination)
                break

        date_range = (end_date - start_date).days

        enrollment_date = start_date + timedelta(
            days=random.randint(0, date_range)
        )

        status = random.choices(
            ["Completed", "In Progress", "Withdrawn"],
            weights=[75, 20, 5]
        )[0]

        grade = (
            round(random.uniform(50, 100), 2)
            if status == "Completed"
            else None
        )

        enrollment = {
            "SourceEnrollmentID": f"ENR{index:07d}",
            "SourceStudentID": student_id,
            "SourceCourseID": course["SourceCourseID"],
            "SourceDepartmentID": course["SourceDepartmentID"],
            "EnrollmentDate": enrollment_date.isoformat(),
            "AcademicYear": academic_year,
            "SemesterName": semester,
            "Grade": grade,
            "EnrollmentStatus": status
        }

        json.dump(enrollment, file, ensure_ascii=False)

        if index < NUMBER_OF_ENROLLMENTS:
            file.write(",\n")

        if index % 25_000 == 0:
            print(f"Enrollments generated: {index:,}")

    file.write("\n]\n")

print("\n===================================")
print("DATA GENERATION COMPLETED")
print("===================================")
print(f"Students: {NUMBER_OF_STUDENTS:,}")
print(f"Courses: {len(courses):,}")
print(f"Departments: {len(departments):,}")
print(f"Enrollments: {NUMBER_OF_ENROLLMENTS:,}")
print(f"Output directory: {OUTPUT_DIR}")
