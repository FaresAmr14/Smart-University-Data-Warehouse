/*
    Step 3: Create dimension tables.
    Simplified design:
    - DepartmentKey is not stored in Dim_Student.
    - Department is linked directly to Fact_Enrollment.
    - SCD Type 2 is prepared for Dim_Student.
*/
USE SmartUniversityDW;
GO

IF OBJECT_ID(N'dw.Dim_Department', N'U') IS NULL
BEGIN
    CREATE TABLE dw.Dim_Department
    (
        DepartmentKey   INT IDENTITY(1,1) NOT NULL,
        DepartmentID    NVARCHAR(30) NOT NULL,
        DepartmentName  NVARCHAR(150) NOT NULL,
        FacultyName     NVARCHAR(150) NULL,
        CONSTRAINT PK_Dim_Department PRIMARY KEY (DepartmentKey)
    );
    CREATE UNIQUE INDEX UX_Dim_Department_DepartmentID
        ON dw.Dim_Department(DepartmentID);
END;
GO

IF OBJECT_ID(N'dw.Dim_Student', N'U') IS NULL
BEGIN
    CREATE TABLE dw.Dim_Student
    (
        StudentKey      INT IDENTITY(1,1) NOT NULL,
        StudentID       NVARCHAR(30) NOT NULL,
        FirstName       NVARCHAR(100) NULL,
        LastName        NVARCHAR(100) NULL,
        Gender          NVARCHAR(20) NULL,
        DateOfBirth     DATE NULL,
        Email           NVARCHAR(255) NULL,
        EffectiveFrom   DATETIME2(0) NOT NULL,
        EffectiveTo     DATETIME2(0) NOT NULL,
        IsCurrent       BIT NOT NULL,
        VersionNumber   INT NOT NULL,
        CONSTRAINT PK_Dim_Student PRIMARY KEY (StudentKey),
        CONSTRAINT CK_Dim_Student_EffectiveDates
            CHECK (EffectiveTo > EffectiveFrom),
        CONSTRAINT CK_Dim_Student_VersionNumber
            CHECK (VersionNumber >= 1)
    );

    CREATE UNIQUE INDEX UX_Dim_Student_CurrentVersion
        ON dw.Dim_Student(StudentID)
        WHERE IsCurrent = 1;
END;
GO

IF OBJECT_ID(N'dw.Dim_Course', N'U') IS NULL
BEGIN
    CREATE TABLE dw.Dim_Course
    (
        CourseKey       INT IDENTITY(1,1) NOT NULL,
        CourseID        NVARCHAR(30) NOT NULL,
        CourseName      NVARCHAR(150) NOT NULL,
        CreditHours     DECIMAL(4,1) NULL,
        CourseLevel     NVARCHAR(50) NULL,
        CONSTRAINT PK_Dim_Course PRIMARY KEY (CourseKey),
        CONSTRAINT CK_Dim_Course_CreditHours
            CHECK (CreditHours IS NULL OR CreditHours >= 0)
    );
    CREATE UNIQUE INDEX UX_Dim_Course_CourseID
        ON dw.Dim_Course(CourseID);
END;
GO

IF OBJECT_ID(N'dw.Dim_Time', N'U') IS NULL
BEGIN
    CREATE TABLE dw.Dim_Time
    (
        TimeKey         INT NOT NULL, -- Recommended format: YYYYMMDD
        FullDate        DATE NOT NULL,
        [Day]           TINYINT NOT NULL,
        [Month]         TINYINT NOT NULL,
        MonthName       NVARCHAR(20) NOT NULL,
        [Quarter]       TINYINT NOT NULL,
        [Year]          SMALLINT NOT NULL,
        CONSTRAINT PK_Dim_Time PRIMARY KEY (TimeKey),
        CONSTRAINT UQ_Dim_Time_FullDate UNIQUE (FullDate),
        CONSTRAINT CK_Dim_Time_Month CHECK ([Month] BETWEEN 1 AND 12),
        CONSTRAINT CK_Dim_Time_Day CHECK ([Day] BETWEEN 1 AND 31),
        CONSTRAINT CK_Dim_Time_Quarter CHECK ([Quarter] BETWEEN 1 AND 4)
    );
END;
GO

IF OBJECT_ID(N'dw.Dim_AcademicTerm', N'U') IS NULL
BEGIN
    CREATE TABLE dw.Dim_AcademicTerm
    (
        AcademicTermKey INT IDENTITY(1,1) NOT NULL,
        AcademicYear    NVARCHAR(20) NOT NULL,
        SemesterName    NVARCHAR(30) NOT NULL,
        StartDate       DATE NULL,
        EndDate         DATE NULL,
        CONSTRAINT PK_Dim_AcademicTerm PRIMARY KEY (AcademicTermKey),
        CONSTRAINT CK_Dim_AcademicTerm_Dates
            CHECK (StartDate IS NULL OR EndDate IS NULL OR EndDate >= StartDate)
    );
END;
GO
