# Data Lineage

## Purpose
Data lineage explains where warehouse records originated and which source records contributed to target objects.

## Implementation
Lineage persistence is implemented in `scripts/load_dimensions_and_fact.py`, in the `record_lineage` processing.

The target SQL Server table is `dbo.Data_Lineage`.

The recorded metadata includes:
- `BatchID`
- `SourceSystem`
- `SourceFile`
- `SourceRowID`
- `TargetSchema`
- `TargetTable`
- `TransformationNote`
- `RecordedAt`

## Current mapping pattern
For the baseline DW load, source-to-target lineage was recorded for:

| Source file | Target |
|---|---|
| `students.csv` | `dw.Dim_Student` |
| `courses.csv` | `dw.Dim_Course` |
| `departments.json` | `dw.Dim_Department` |
| `enrollments.json` | `dw.Dim_AcademicTerm` |
| `enrollments.json` | `dw.Dim_Time` |
| `enrollments.json` | `dw.Fact_Enrollment` |

Incremental student changes also create lineage records for the corresponding student dimension load.

## Important interpretation
The lineage table records source-row-to-target-resolution relationships, not only newly inserted dimension rows. Therefore, an enrollment source row may have a lineage record for the Academic Term or Time dimension member it resolves to. Many source enrollments can legitimately resolve to the same dimension row.

For the baseline batch, 150,000 enrollment source rows were associated with `dw.Dim_AcademicTerm` and 150,000 with `dw.Dim_Time`, while the actual dimensions contained 8 academic-term rows and 1,089 time rows. This is expected under the current lineage design and is not evidence of duplicated dimension members.

## Integrity checks
`scripts/final_data_warehouse_validation.py` checks that:
- every lineage record references an existing ETL batch;
- duplicate mappings for the same batch, source file, source row, target schema, and target table do not exist.

## Future extension
If the lineage design is changed to store only physical insert/update events, update this document and the validation expectations together. Do not change the interpretation without changing the implementation and its tests.
