/*
    Step 6: Create staging tables.
    Staging columns are nullable to allow raw source intake.
    No source data is inserted by this script.
*/
USE SmartUniversityDW;
GO

IF OBJECT_ID(N'stg.Student', N'U') IS NULL
BEGIN
    CREATE TABLE stg.Student
    (
        StagingStudentID BIGINT IDENTITY(1,1) NOT NULL,
        SourceStudentID  NVARCHAR(100) NULL,
        FirstName        NVARCHAR(4000) NULL,
        LastName         NVARCHAR(4000) NULL,
        Gender           NVARCHAR(100) NULL,
        DateOfBirth      NVARCHAR(100) NULL,
        Email            NVARCHAR(1000) NULL,
        SourceSystem     NVARCHAR(150) NULL,
        SourceFile       NVARCHAR(260) NULL,
        SourceRowID      NVARCHAR(100) NULL,
        BatchID          BIGINT NULL,
        LoadedAt         DATETIME2(0) NOT NULL
            CONSTRAINT DF_stg_Student_LoadedAt DEFAULT (SYSUTCDATETIME()),
        RowHash          VARBINARY(32) NULL,
        CONSTRAINT PK_stg_Student PRIMARY KEY (StagingStudentID),
        CONSTRAINT FK_stg_Student_Batch
            FOREIGN KEY (BatchID) REFERENCES dbo.ETL_Batch(BatchID)
    );
END;
GO

IF OBJECT_ID(N'stg.Course', N'U') IS NULL
BEGIN
    CREATE TABLE stg.Course
    (
        StagingCourseID BIGINT IDENTITY(1,1) NOT NULL,
        SourceCourseID  NVARCHAR(100) NULL,
        CourseName      NVARCHAR(4000) NULL,
        CreditHours     NVARCHAR(100) NULL,
        CourseLevel     NVARCHAR(100) NULL,
        SourceSystem    NVARCHAR(150) NULL,
        SourceFile      NVARCHAR(260) NULL,
        SourceRowID     NVARCHAR(100) NULL,
        BatchID         BIGINT NULL,
        LoadedAt        DATETIME2(0) NOT NULL
            CONSTRAINT DF_stg_Course_LoadedAt DEFAULT (SYSUTCDATETIME()),
        RowHash         VARBINARY(32) NULL,
        CONSTRAINT PK_stg_Course PRIMARY KEY (StagingCourseID),
        CONSTRAINT FK_stg_Course_Batch
            FOREIGN KEY (BatchID) REFERENCES dbo.ETL_Batch(BatchID)
    );
END;
GO

IF OBJECT_ID(N'stg.Department', N'U') IS NULL
BEGIN
    CREATE TABLE stg.Department
    (
        StagingDepartmentID BIGINT IDENTITY(1,1) NOT NULL,
        SourceDepartmentID  NVARCHAR(100) NULL,
        DepartmentName      NVARCHAR(4000) NULL,
        FacultyName         NVARCHAR(4000) NULL,
        SourceSystem        NVARCHAR(150) NULL,
        SourceFile          NVARCHAR(260) NULL,
        SourceRowID         NVARCHAR(100) NULL,
        BatchID             BIGINT NULL,
        LoadedAt            DATETIME2(0) NOT NULL
            CONSTRAINT DF_stg_Department_LoadedAt DEFAULT (SYSUTCDATETIME()),
        RowHash             VARBINARY(32) NULL,
        CONSTRAINT PK_stg_Department PRIMARY KEY (StagingDepartmentID),
        CONSTRAINT FK_stg_Department_Batch
            FOREIGN KEY (BatchID) REFERENCES dbo.ETL_Batch(BatchID)
    );
END;
GO

IF OBJECT_ID(N'stg.Enrollment', N'U') IS NULL
BEGIN
    CREATE TABLE stg.Enrollment
    (
        StagingEnrollmentID BIGINT IDENTITY(1,1) NOT NULL,
        SourceEnrollmentID  NVARCHAR(100) NULL,
        SourceStudentID     NVARCHAR(100) NULL,
        SourceCourseID      NVARCHAR(100) NULL,
        SourceDepartmentID  NVARCHAR(100) NULL,
        EnrollmentDate      NVARCHAR(100) NULL,
        AcademicYear        NVARCHAR(100) NULL,
        SemesterName        NVARCHAR(100) NULL,
        Grade               NVARCHAR(100) NULL,
        EnrollmentStatus    NVARCHAR(100) NULL,
        SourceSystem        NVARCHAR(150) NULL,
        SourceFile          NVARCHAR(260) NULL,
        SourceRowID         NVARCHAR(100) NULL,
        BatchID             BIGINT NULL,
        LoadedAt            DATETIME2(0) NOT NULL
            CONSTRAINT DF_stg_Enrollment_LoadedAt DEFAULT (SYSUTCDATETIME()),
        RowHash             VARBINARY(32) NULL,
        CONSTRAINT PK_stg_Enrollment PRIMARY KEY (StagingEnrollmentID),
        CONSTRAINT FK_stg_Enrollment_Batch
            FOREIGN KEY (BatchID) REFERENCES dbo.ETL_Batch(BatchID)
    );
END;
GO
