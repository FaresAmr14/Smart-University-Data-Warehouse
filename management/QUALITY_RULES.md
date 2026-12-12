# Data Quality Rules and Validation

## Purpose
This document describes the current data-quality validation layers and where they are implemented. It is documentation only; the Python scripts remain the source of truth for executable rules.

## Validation layers

### 1. Source-data validation
Implemented in `scripts/validate_data.py`.

The project validates the generated source datasets before warehouse loading. The baseline source validation reported 160,220 valid source records and no duplicate, foreign-key, invalid-grade, or invalid-status issues.

The source files are:
- `data/sources/students.csv`
- `data/sources/courses.csv`
- `data/sources/departments.json`
- `data/sources/enrollments.json`

### 2. Intentional quality-issue test data
Implemented by:
- `scripts/generate_quality_issues.py`
- `scripts/validate_quality_issues.py`

Test inputs are stored under `data/test_data/quality_issues/`. They are deliberately constructed to exercise quality checks and should not be confused with the clean production-like synthetic source datasets.

### 3. Warehouse-level validation
Implemented in `scripts/final_data_warehouse_validation.py`.

The final validation includes the following groups:

| Area | Validation expectation |
|---|---|
| Dimension row counts | Baseline counts match the expected warehouse dataset. |
| Dimension business keys | No duplicate business keys in dimensions. |
| Fact uniqueness | No duplicate or null `EnrollmentID` values. |
| Fact measure | `EnrollmentCount` equals 1 at the declared fact grain. |
| Grade | Grade values are within the accepted range enforced by the validation script. |
| Enrollment status | Status belongs to `Completed`, `In Progress`, or `Withdrawn`. |
| Referential integrity | Every fact foreign key resolves to its corresponding dimension. |
| Foreign-key constraints | Expected five fact foreign keys exist, are enabled, and are trusted. |
| SCD Type 2 | Exactly one current version per student; valid effective-date intervals; no overlapping versions; unique version numbers; current rows use the open-ended end date. |
| Time dimension | `TimeKey` is consistent with the date represented by the row. |
| ETL control | No DW batch remains in `Running` state. |
| Lineage integrity | No orphan lineage records and no duplicate source-to-target lineage mappings. |
| Test cleanup | Known test department records are absent from both DW and staging. |

## Verified final result
The user-run final validation reported:

- Checks Passed: 33
- Checks Failed: 0
- Total Checks: 33
- Result: `ALL FINAL DATA WAREHOUSE CHECKS PASSED`

This is the result of the validation run at the time it was executed. Run the validation script again after material changes to confirm the current database state.

## Handling failures
A failed quality check should be investigated before loading or presenting affected data. Preserve the original source and batch identifiers when reporting an issue so that the affected data can be traced.

Do not silently modify source data merely to make a test pass. Keep intentional bad test records in the dedicated `data/test_data/quality_issues/` area.
