# Smart University Data Warehouse — Database

## Design
- `dw`: Star-schema dimensions and fact table.
- `stg`: Raw intake tables for CSV/JSON source data.
- `dbo`: ETL batch tracking, error logging, and data lineage.

## Fact grain
One row in `dw.Fact_Enrollment` represents one student's enrollment in one course during one academic term.

## Simplified department relationship
`dw.Dim_Department` is linked directly to `dw.Fact_Enrollment`.
`dw.Dim_Student` does not contain `DepartmentKey` to keep the student dimension independent and avoid an extra snowflake relationship.

## SCD Type 2
`dw.Dim_Student` includes `EffectiveFrom`, `EffectiveTo`, `IsCurrent`, and `VersionNumber`.
The ETL process must expire the previous current row and insert a new version when tracked student attributes change.

## Run order
Run the scripts in SSMS in this order:
1. `01_Create_Database.sql` (connected to `master`)
2. `02_Create_Schemas.sql`
3. `03_Create_Dimensions.sql`
4. `04_Create_Fact_Enrollment.sql`
5. `05_Create_ETL_Control_Tables.sql`
6. `06_Create_Staging_Tables.sql`

## Important
- These scripts create database objects only.
- No sample or random data is inserted.
- Staging column details may be adjusted once actual CSV/JSON source structures are available.
- Grade range is currently constrained to 0–100; confirm this matches the university grading policy before production use.
- `Dim_Time` is a calendar date dimension; academic year and semester are stored in `Dim_AcademicTerm`.
