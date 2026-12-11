/*
    Smart University Data Warehouse
    Step 1: Create the database.
    Run this script while connected to master.
    No sample data is inserted.
*/
USE master;
GO

IF DB_ID(N'SmartUniversityDW') IS NULL
BEGIN
    CREATE DATABASE SmartUniversityDW;
END;
GO
