# Smart University Data Warehouse
## Data Dictionary – Version 2.0

**Status:** Draft – Aligned with Current SQL Scripts  
**Database:** SmartUniversityDW  
**Technology:** Microsoft SQL Server

---

# 1. Project Overview

Smart University Data Warehouse is a centralized university data integration and management system.

It integrates university data from multiple sources using Python ETL pipelines and Microsoft SQL Server.

The system uses a Star Schema design with staging tables, dimension tables, fact tables, and ETL management tables.

# 2. Database Architecture

The database contains three schemas:

| Schema | Purpose |
|---|---|
| dbo | ETL monitoring, error logging, and data lineage |
| dw | Data Warehouse dimension and fact tables |
| stg | Raw source data staging tables |

# 3. Dimension Tables

## 3.1 dw.Dim_Department

Stores university department information.

| Column | Data Type | Description |
|---|---|---|
| DepartmentKey | INT IDENTITY(1,1) | Surrogate Primary Key |
| DepartmentID | NVARCHAR(30) | Original Department ID |
| DepartmentName | NVARCHAR(150) | Department Name |
| FacultyName | NVARCHAR(150) NULL | Faculty Name |

**Primary Key:** DepartmentKey

**Unique Index:** DepartmentID

## 3.2 dw.Dim_Student

Stores student information and historical versions using SCD Type 2.

| Column | Data Type | Description |
|---|---|---|
| StudentKey | INT IDENTITY(1,1) | Surrogate Primary Key |
| StudentID | NVARCHAR(30) | Original Student ID |
| FirstName | NVARCHAR(100) NULL | Student First Name |
| LastName | NVARCHAR(100) NULL | Student Last Name |
| Gender | NVARCHAR(20) NULL | Student Gender |
| DateOfBirth | DATE NULL | Date of Birth |
| Email | NVARCHAR(255) NULL | Student Email |
| EffectiveFrom | DATETIME2(0) | Start of record validity |
| EffectiveTo | DATETIME2(0) | End of record validity |
| IsCurrent | BIT | Current version indicator |
| VersionNumber | INT | Version number |

**Primary Key:** StudentKey

**Unique Filtered Index:** StudentID where IsCurrent = 1.

**SCD Type 2:** When tracked student attributes change, the previous record is expired and a new version is inserted.

## 3.3 dw.Dim_Course

Stores academic course information.

| Column | Data Type | Description |
|---|---|---|
| CourseKey | INT IDENTITY(1,1) | Surrogate Primary Key |
| CourseID | NVARCHAR(30) | Original Course ID |
| CourseName | NVARCHAR(150) | Course Name |
| CreditHours | DECIMAL(4,1) NULL | Course Credit Hours |
| CourseLevel | NVARCHAR(50) NULL | Course Level |

**Primary Key:** CourseKey

**Unique Index:** CourseID

**Constraint:** CreditHours must be greater than or equal to zero when provided.

## 3.4 dw.Dim_Time

Stores calendar date information.

| Column | Data Type | Description |
|---|---|---|
| TimeKey | INT | Date Key (YYYYMMDD) |
| FullDate | DATE | Full Calendar Date |
| Day | TINYINT | Day Number |
| Month | TINYINT | Month Number |
| MonthName | NVARCHAR(20) | Month Name |
| Quarter | TINYINT | Quarter Number |
| Year | SMALLINT | Calendar Year |

**Primary Key:** TimeKey

**Unique Constraint:** FullDate

## 3.5 dw.Dim_AcademicTerm

Stores academic year and semester information.

| Column | Data Type | Description |
|---|---|---|
| AcademicTermKey | INT IDENTITY(1,1) | Surrogate Primary Key |
| AcademicYear | NVARCHAR(20) | Academic Year |
| SemesterName | NVARCHAR(30) | Semester Name |
| StartDate | DATE NULL | Semester Start Date |
| EndDate | DATE NULL | Semester End Date |

**Primary Key:** AcademicTermKey

**Constraint:** EndDate must not be earlier than StartDate when both dates are provided.

---

# 4. Fact Table

## 4.1 dw.Fact_Enrollment

Stores student course enrollment records.

**Fact Grain:** One row represents one student's enrollment in one course during one academic term.

| Column | Data Type | Description |
|---|---|---|
| EnrollmentKey | BIGINT IDENTITY(1,1) | Surrogate Primary Key |
| EnrollmentID | NVARCHAR(40) | Original Enrollment ID |
| StudentKey | INT | Student Dimension Foreign Key |
| CourseKey | INT | Course Dimension Foreign Key |
| DepartmentKey | INT | Department Dimension Foreign Key |
| TimeKey | INT | Calendar Date Dimension Foreign Key |
| AcademicTermKey | INT | Academic Term Dimension Foreign Key |
| EnrollmentCount | INT | Enrollment Count, default 1 |
| Grade | DECIMAL(5,2) NULL | Student Grade |
| EnrollmentStatus | NVARCHAR(30) NULL | Enrollment Status |

**Primary Key:** EnrollmentKey

**Unique Constraint:** EnrollmentID

**Foreign Keys:**
- StudentKey → dw.Dim_Student.StudentKey
- CourseKey → dw.Dim_Course.CourseKey
- DepartmentKey → dw.Dim_Department.DepartmentKey
- TimeKey → dw.Dim_Time.TimeKey
- AcademicTermKey → dw.Dim_AcademicTerm.AcademicTermKey

**Constraints:**
- EnrollmentCount must be greater than or equal to zero.
- Grade must be between 0 and 100 when provided.

---

# 5. Staging Tables

The staging schema receives raw records from CSV and JSON sources before transformation and loading.

Staging columns are generally nullable to allow initial raw data intake.

## 5.1 stg.Student

| Column | Data Type |
|---|---|
| StagingStudentID | BIGINT IDENTITY(1,1) |
| SourceStudentID | NVARCHAR(100) NULL |
| FirstName | NVARCHAR(4000) NULL |
| LastName | NVARCHAR(4000) NULL |
| Gender | NVARCHAR(100) NULL |
| DateOfBirth | NVARCHAR(100) NULL |
| Email | NVARCHAR(1000) NULL |
| SourceSystem | NVARCHAR(150) NULL |
| SourceFile | NVARCHAR(260) NULL |
| SourceRowID | NVARCHAR(100) NULL |
| BatchID | BIGINT NULL |
| LoadedAt | DATETIME2(0) |
| RowHash | VARBINARY(32) NULL |

## 5.2 stg.Course

| Column | Data Type |
|---|---|
| StagingCourseID | BIGINT IDENTITY(1,1) |
| SourceCourseID | NVARCHAR(100) NULL |
| CourseName | NVARCHAR(4000) NULL |
| CreditHours | NVARCHAR(100) NULL |
| CourseLevel | NVARCHAR(100) NULL |
| SourceSystem | NVARCHAR(150) NULL |
| SourceFile | NVARCHAR(260) NULL |
| SourceRowID | NVARCHAR(100) NULL |
| BatchID | BIGINT NULL |
| LoadedAt | DATETIME2(0) |
| RowHash | VARBINARY(32) NULL |

## 5.3 stg.Department

| Column | Data Type |
|---|---|
| StagingDepartmentID | BIGINT IDENTITY(1,1) |
| SourceDepartmentID | NVARCHAR(100) NULL |
| DepartmentName | NVARCHAR(4000) NULL |
| FacultyName | NVARCHAR(4000) NULL |
| SourceSystem | NVARCHAR(150) NULL |
| SourceFile | NVARCHAR(260) NULL |
| SourceRowID | NVARCHAR(100) NULL |
| BatchID | BIGINT NULL |
| LoadedAt | DATETIME2(0) |
| RowHash | VARBINARY(32) NULL |

## 5.4 stg.Enrollment

| Column | Data Type |
|---|---|
| StagingEnrollmentID | BIGINT IDENTITY(1,1) |
| SourceEnrollmentID | NVARCHAR(100) NULL |
| SourceStudentID | NVARCHAR(100) NULL |
| SourceCourseID | NVARCHAR(100) NULL |
| SourceDepartmentID | NVARCHAR(100) NULL |
| EnrollmentDate | NVARCHAR(100) NULL |
| AcademicYear | NVARCHAR(100) NULL |
| SemesterName | NVARCHAR(100) NULL |
| Grade | NVARCHAR(100) NULL |
| EnrollmentStatus | NVARCHAR(100) NULL |
| SourceSystem | NVARCHAR(150) NULL |
| SourceFile | NVARCHAR(260) NULL |
| SourceRowID | NVARCHAR(100) NULL |
| BatchID | BIGINT NULL |
| LoadedAt | DATETIME2(0) |
| RowHash | VARBINARY(32) NULL |

**Staging Notes:**
- Staging records retain source information.
- BatchID links staging records to ETL batches.
- RowHash is available to support duplicate and change detection.
- Raw values are stored as text in several columns and require validation and conversion before warehouse loading.

---

# 6. ETL Management Tables

## 6.1 dbo.ETL_Batch

Tracks ETL execution batches.

| Column | Data Type | Description |
|---|---|---|
| BatchID | BIGINT IDENTITY(1,1) | Primary Key |
| PipelineName | NVARCHAR(150) | Pipeline Name |
| SourceSystem | NVARCHAR(150) NULL | Source System |
| StartedAt | DATETIME2(0) | Batch Start Time |
| CompletedAt | DATETIME2(0) NULL | Batch Completion Time |
| BatchStatus | NVARCHAR(30) | Batch Status |
| RowsRead | BIGINT NULL | Rows Read |
| RowsInserted | BIGINT NULL | Rows Inserted |
| RowsUpdated | BIGINT NULL | Rows Updated |
| RowsRejected | BIGINT NULL | Rows Rejected |

## 6.2 dbo.ETL_ErrorLog

Stores ETL processing errors.

| Column | Data Type | Description |
|---|---|---|
| ErrorLogID | BIGINT IDENTITY(1,1) | Primary Key |
| BatchID | BIGINT NULL | ETL Batch Reference |
| SourceFile | NVARCHAR(260) NULL | Source File |
| SourceRowID | NVARCHAR(100) NULL | Source Row Identifier |
| TargetTable | NVARCHAR(150) NULL | Target Table |
| ErrorCode | NVARCHAR(50) NULL | Error Code |
| ErrorMessage | NVARCHAR(MAX) | Error Description |
| LoggedAt | DATETIME2(0) | Error Timestamp |

**Foreign Key:** BatchID → dbo.ETL_Batch.BatchID

## 6.3 dbo.Data_Lineage

Tracks data origin and processing information.

| Column | Data Type | Description |
|---|---|---|
| LineageID | BIGINT IDENTITY(1,1) | Primary Key |
| BatchID | BIGINT | ETL Batch Reference |
| SourceSystem | NVARCHAR(150) NULL | Source System |
| SourceFile | NVARCHAR(260) NULL | Source File |
| SourceRowID | NVARCHAR(100) NULL | Source Row Identifier |
| TargetSchema | NVARCHAR(128) | Target Schema |
| TargetTable | NVARCHAR(128) | Target Table |
| TransformationNote | NVARCHAR(1000) NULL | Transformation Description |
| RecordedAt | DATETIME2(0) | Record Timestamp |

**Foreign Key:** BatchID → dbo.ETL_Batch.BatchID

---

# 7. Relationships Overview

| Parent Table | Child Table | Relationship |
|---|---|---|
| dw.Dim_Student | dw.Fact_Enrollment | One-to-Many |
| dw.Dim_Course | dw.Fact_Enrollment | One-to-Many |
| dw.Dim_Department | dw.Fact_Enrollment | One-to-Many |
| dw.Dim_Time | dw.Fact_Enrollment | One-to-Many |
| dw.Dim_AcademicTerm | dw.Fact_Enrollment | One-to-Many |
| dbo.ETL_Batch | dbo.ETL_ErrorLog | One-to-Many |
| dbo.ETL_Batch | dbo.Data_Lineage | One-to-Many |
| dbo.ETL_Batch | Staging Tables | One-to-Many |

**Important Design Decision:**

DepartmentKey is stored directly in Fact_Enrollment. The current SQL design does not include DepartmentKey in Dim_Student or Dim_Course.

# 8. Data Management Features

| Feature | Current Implementation Status |
|---|---|
| Star Schema | Dimension and Fact tables created |
| Staging Area | Four staging tables created |
| SCD Type 2 | Dim_Student columns prepared; ETL logic pending |
| Error Logging | ETL_ErrorLog table created |
| Data Lineage | Data_Lineage table created |
| Duplicate Detection | Unique indexes, constraints, and RowHash support |
| Incremental Loading | Requires ETL_Watermark table and ETL logic |
| Data Validation | Some SQL constraints created; Python validation pending |
| Data Quality Logging | Data_Quality_Log table not yet created |
| Data Source Registry | Data_Source table not yet created |
| Version Control | Git and GitHub |

# 9. SQL Script Execution Order

The database scripts are organized as follows:

1. 01_Create_Database.sql
2. 02_Create_Schemas.sql
3. 03_Create_Dimensions.sql
4. 04_Create_Fact_Enrollment.sql
5. 05_Create_ETL_Control_Tables.sql
6. 06_Create_Staging_Tables.sql

# 10. Design Notes and Pending Decisions

1. The current database design uses `dw`, `stg`, and `dbo` schemas.
2. Student historical records are supported through SCD Type 2 columns.
3. Department is linked directly to Fact_Enrollment.
4. Academic year and semester are stored in Dim_AcademicTerm.
5. The fact table currently has a Grade constraint between 0 and 100.
6. Staging columns may be adjusted after the team finalizes the CSV and JSON source structures.
7. ETL_Watermark, Data_Quality_Log, and Data_Source are not present in the current SQL scripts and require separate implementation if approved.
8. SCD Type 2, incremental loading, validation, and lineage require ETL implementation; table structures alone do not complete these features.

**Document Version:** 2.0  
**Status:** Pending Team Approval