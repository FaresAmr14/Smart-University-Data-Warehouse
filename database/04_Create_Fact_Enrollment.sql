/*
    Step 4: Create the fact table.
    Grain: one row per student-course enrollment in one academic term.
*/
USE SmartUniversityDW;
GO

IF OBJECT_ID(N'dw.Fact_Enrollment', N'U') IS NULL
BEGIN
    CREATE TABLE dw.Fact_Enrollment
    (
        EnrollmentKey       BIGINT IDENTITY(1,1) NOT NULL,
        EnrollmentID        NVARCHAR(40) NOT NULL,
        StudentKey          INT NOT NULL,
        CourseKey           INT NOT NULL,
        DepartmentKey       INT NOT NULL,
        TimeKey             INT NOT NULL,
        AcademicTermKey     INT NOT NULL,
        EnrollmentCount     INT NOT NULL
            CONSTRAINT DF_Fact_Enrollment_Count DEFAULT (1),
        Grade               DECIMAL(5,2) NULL,
        EnrollmentStatus    NVARCHAR(30) NULL,

        CONSTRAINT PK_Fact_Enrollment PRIMARY KEY (EnrollmentKey),
        CONSTRAINT UQ_Fact_Enrollment_EnrollmentID UNIQUE (EnrollmentID),
        CONSTRAINT FK_Fact_Enrollment_Student
            FOREIGN KEY (StudentKey) REFERENCES dw.Dim_Student(StudentKey),
        CONSTRAINT FK_Fact_Enrollment_Course
            FOREIGN KEY (CourseKey) REFERENCES dw.Dim_Course(CourseKey),
        CONSTRAINT FK_Fact_Enrollment_Department
            FOREIGN KEY (DepartmentKey) REFERENCES dw.Dim_Department(DepartmentKey),
        CONSTRAINT FK_Fact_Enrollment_Time
            FOREIGN KEY (TimeKey) REFERENCES dw.Dim_Time(TimeKey),
        CONSTRAINT FK_Fact_Enrollment_AcademicTerm
            FOREIGN KEY (AcademicTermKey) REFERENCES dw.Dim_AcademicTerm(AcademicTermKey),
        CONSTRAINT CK_Fact_Enrollment_Count CHECK (EnrollmentCount >= 0),
        CONSTRAINT CK_Fact_Enrollment_Grade CHECK (Grade IS NULL OR Grade BETWEEN 0 AND 100)
    );

    CREATE INDEX IX_Fact_Enrollment_StudentKey
        ON dw.Fact_Enrollment(StudentKey);
    CREATE INDEX IX_Fact_Enrollment_CourseKey
        ON dw.Fact_Enrollment(CourseKey);
    CREATE INDEX IX_Fact_Enrollment_DepartmentKey
        ON dw.Fact_Enrollment(DepartmentKey);
    CREATE INDEX IX_Fact_Enrollment_TimeKey
        ON dw.Fact_Enrollment(TimeKey);
    CREATE INDEX IX_Fact_Enrollment_AcademicTermKey
        ON dw.Fact_Enrollment(AcademicTermKey);
END;
GO
