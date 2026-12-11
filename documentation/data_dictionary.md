# Smart University Data Warehouse
## Data Dictionary – Version 1.0

### 1. Project Overview
A centralized university data integration and management system using Microsoft SQL Server and Python ETL pipelines.

### 2. Database Architecture

The database consists of four main areas:

1. **Staging Area:** Receives raw data from CSV and JSON sources.
2. **Data Warehouse:** Stores cleaned and integrated data using a Star Schema.
3. **ETL Management:** Tracks loading batches, errors, and watermarks.
4. **Data Governance:** Tracks data lineage and data quality results.

---

### 3. Dimension Tables

#### 3.1 Dim_Student

| Column | Data Type | Description |
|---|---|---|
| StudentKey | INT IDENTITY | Surrogate Primary Key |
| StudentID | NVARCHAR(30) | Original Student ID |
| StudentName | NVARCHAR(150) | Student Full Name |
| DepartmentKey | INT | Department Foreign Key |
| ValidFrom | DATETIME2 | Start of record validity |
| ValidTo | DATETIME2 | End of record validity |
| IsCurrent | BIT | Current record indicator |
| SourceSystem | NVARCHAR(50) | Original data source |

**Primary Key:** StudentKey  
**Foreign Key:** DepartmentKey → Dim_Department.DepartmentKey

**SCD Type 2:** When a student's department changes, the old record is retained and a new version is inserted.

#### 3.2 Dim_Course

| Column | Data Type | Description |
|---|---|---|
| CourseKey | INT IDENTITY | Surrogate Primary Key |
| CourseID | NVARCHAR(30) | Original Course ID |
| CourseName | NVARCHAR(150) | Course Name |
| CreditHours | DECIMAL(4,1) | Course Credit Hours |
| DepartmentKey | INT | Department Foreign Key |

**Primary Key:** CourseKey  
**Foreign Key:** DepartmentKey → Dim_Department.DepartmentKey

#### 3.3 Dim_Department

| Column | Data Type | Description |
|---|---|---|
| DepartmentKey | INT IDENTITY | Surrogate Primary Key |
| DepartmentID | NVARCHAR(30) | Original Department ID |
| DepartmentName | NVARCHAR(100) | Department Name |

**Primary Key:** DepartmentKey

#### 3.4 Dim_Time

| Column | Data Type | Description |
|---|---|---|
| TimeKey | INT | Date key in YYYYMMDD format |
| FullDate | DATE | Full calendar date |
| Day | TINYINT | Day number |
| Month | TINYINT | Month number |
| Quarter | TINYINT | Quarter number |
| Year | SMALLINT | Calendar year |

**Primary Key:** TimeKey

---

### 4. Fact Table

#### 4.1 Fact_Enrollment

**Grain:** One row represents one student's enrollment in one course on a specific enrollment date.

| Column | Data Type | Description |
|---|---|---|
| EnrollmentKey | BIGINT IDENTITY | Primary Key |
| StudentKey | INT | Student Dimension FK |
| CourseKey | INT | Course Dimension FK |
| TimeKey | INT | Time Dimension FK |
| EnrollmentStatus | NVARCHAR(30) | Enrollment Status |
| SourceEnrollmentID | NVARCHAR(50) | Original Enrollment ID |
| BatchID | BIGINT | ETL Batch Reference |

**Foreign Keys:**
- StudentKey → Dim_Student.StudentKey
- CourseKey → Dim_Course.CourseKey
- TimeKey → Dim_Time.TimeKey

---

### 5. Staging Tables

Staging tables temporarily hold source records before validation and loading.

| Table | Purpose |
|---|---|
| Stg_Student | Raw student records |
| Stg_Course | Raw course records |
| Stg_Department | Raw department records |
| Stg_Enrollment | Raw enrollment records |

Common staging metadata:

- SourceRecordID
- SourceSystem
- SourceFileName
- BatchID
- ExtractedAt
- ModifiedDate

---

### 6. ETL Management Tables

#### ETL_Batch_Log
Tracks each ETL execution.

- BatchID – Primary Key
- PipelineName
- StartTime
- EndTime
- BatchStatus
- RecordsRead
- RecordsInserted
- RecordsUpdated
- RecordsRejected

#### ETL_Error_Log
Stores processing errors.

- ErrorID – Primary Key
- BatchID
- SourceRecordID
- ErrorMessage
- ErrorType
- ErrorTimestamp

#### ETL_Watermark
Tracks incremental loading progress.

- WatermarkID – Primary Key
- SourceName
- LastSuccessfulModifiedDate
- LastSuccessfulBatchID

---

### 7. Data Governance Tables

#### Data_Source
Registers data sources.

- SourceID – Primary Key
- SourceName
- SourceType
- FileLocation
- IsActive

#### Data_Lineage
Tracks data origin and processing.

- LineageID – Primary Key
- BatchID
- SourceID
- SourceRecordID
- TargetTable
- TargetRecordID
- ProcessingTimestamp

#### Data_Quality_Log
Records data quality checks.

- QualityLogID – Primary Key
- BatchID
- TableName
- ColumnName
- RuleName
- FailedRecords
- CheckTimestamp

---

### 8. Data Management Features

| Feature | Implementation |
|---|---|
| Incremental Loading | ModifiedDate and ETL_Watermark |
| Data Validation | Python checks and SQL constraints |
| Duplicate Detection | Business keys and duplicate checks |
| Data Lineage | Data_Lineage table |
| Error Logging | ETL_Error_Log |
| Version Control | Git and GitHub |
| SCD Type 2 | Dim_Student historical records |

---

### 9. Naming Conventions

- Dimension tables: Dim_
- Fact tables: Fact_
- Staging tables: Stg_
- Primary keys: TableName + Key
- Foreign keys: Referenced dimension key
- ETL management tables: ETL_
- All timestamps: DATETIME2

---

### 10. Design Notes

1. StudentID, CourseID, and DepartmentID are business identifiers, not warehouse surrogate keys.
2. Student history must be preserved using SCD Type 2.
3. Fact_Enrollment references the correct historical StudentKey.
4. Staging records must retain their source and batch information.
5. Database constraints must protect referential integrity.
6. All team members must agree on schema changes before implementation.

**Document Status:** Draft – Pending Team Review  
**Version:** 1.0