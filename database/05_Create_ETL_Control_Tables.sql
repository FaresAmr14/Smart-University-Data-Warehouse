/*
    Step 5: Create ETL monitoring and lineage tables.
*/
USE SmartUniversityDW;
GO

IF OBJECT_ID(N'dbo.ETL_Batch', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.ETL_Batch
    (
        BatchID         BIGINT IDENTITY(1,1) NOT NULL,
        PipelineName    NVARCHAR(150) NOT NULL,
        SourceSystem    NVARCHAR(150) NULL,
        StartedAt       DATETIME2(0) NOT NULL
            CONSTRAINT DF_ETL_Batch_StartedAt DEFAULT (SYSUTCDATETIME()),
        CompletedAt     DATETIME2(0) NULL,
        BatchStatus     NVARCHAR(30) NOT NULL,
        RowsRead        BIGINT NULL,
        RowsInserted    BIGINT NULL,
        RowsUpdated     BIGINT NULL,
        RowsRejected    BIGINT NULL,
        CONSTRAINT PK_ETL_Batch PRIMARY KEY (BatchID)
    );
END;
GO

IF OBJECT_ID(N'dbo.ETL_ErrorLog', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.ETL_ErrorLog
    (
        ErrorLogID      BIGINT IDENTITY(1,1) NOT NULL,
        BatchID         BIGINT NULL,
        SourceFile      NVARCHAR(260) NULL,
        SourceRowID     NVARCHAR(100) NULL,
        TargetTable     NVARCHAR(150) NULL,
        ErrorCode       NVARCHAR(50) NULL,
        ErrorMessage    NVARCHAR(MAX) NOT NULL,
        LoggedAt        DATETIME2(0) NOT NULL
            CONSTRAINT DF_ETL_ErrorLog_LoggedAt DEFAULT (SYSUTCDATETIME()),
        CONSTRAINT PK_ETL_ErrorLog PRIMARY KEY (ErrorLogID),
        CONSTRAINT FK_ETL_ErrorLog_Batch
            FOREIGN KEY (BatchID) REFERENCES dbo.ETL_Batch(BatchID)
    );
END;
GO

IF OBJECT_ID(N'dbo.Data_Lineage', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.Data_Lineage
    (
        LineageID           BIGINT IDENTITY(1,1) NOT NULL,
        BatchID             BIGINT NOT NULL,
        SourceSystem        NVARCHAR(150) NULL,
        SourceFile          NVARCHAR(260) NULL,
        SourceRowID         NVARCHAR(100) NULL,
        TargetSchema        NVARCHAR(128) NOT NULL,
        TargetTable         NVARCHAR(128) NOT NULL,
        TransformationNote  NVARCHAR(1000) NULL,
        RecordedAt          DATETIME2(0) NOT NULL
            CONSTRAINT DF_Data_Lineage_RecordedAt DEFAULT (SYSUTCDATETIME()),
        CONSTRAINT PK_Data_Lineage PRIMARY KEY (LineageID),
        CONSTRAINT FK_Data_Lineage_Batch
            FOREIGN KEY (BatchID) REFERENCES dbo.ETL_Batch(BatchID)
    );
END;
GO
