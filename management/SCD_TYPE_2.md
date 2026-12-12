# Student Dimension — SCD Type 2

## Purpose
Slowly Changing Dimension Type 2 preserves historical versions of a student's descriptive attributes instead of overwriting the previous version.

## Implementation
The operational implementation is in `scripts/load_dimensions_and_fact.py`, in the student dimension loading logic (`load_students`).

The target table is `dw.Dim_Student`.

The dimension uses:
- `EffectiveFrom`
- `EffectiveTo`
- `IsCurrent`
- `VersionNumber`

## Expected behavior

### New student
A new student is inserted as the first version:
- `VersionNumber = 1`
- `IsCurrent = 1`
- `EffectiveFrom` uses the project's initial effective date convention.
- `EffectiveTo` uses the open-ended current-row date.

### Changed student
When tracked student attributes change:
1. Close the existing current version by setting its `EffectiveTo` to the change timestamp.
2. Set the old version's `IsCurrent` to `0`.
3. Insert a new version with the changed attributes.
4. Set the new version's `IsCurrent` to `1`.
5. Increment `VersionNumber`.

Unchanged source rows should not create a new student dimension version.

## Current test evidence
The incremental SCD2 test created two versions for the controlled test student:
- Version 1 was closed and marked non-current.
- Version 2 was inserted and marked current.

The final validation subsequently passed checks for:
- exactly one current version per student;
- valid effective-date ranges;
- no overlapping effective-date ranges;
- no duplicate version numbers;
- current rows using the expected open-ended `EffectiveTo` value.

## Precision note
The SQL column uses `datetime2(0)` precision. Comparisons in validation should use a value converted to `datetime2(0)` so that fractional-second precision differences do not create false failures.

## Operational caution
Do not manually update historical student versions as part of normal loading. The ETL transformation is responsible for closing the previous version and inserting the new one within its transaction.
