# wafer_dbt - dbt Core project (MySQL)

Builds the wafer analytics warehouse from the raw staging tables.

```
wafer_staging.*  ->  stg_* (views)  ->  int_*_validated (tables)  ->  int_*_clean (views)  ->  marts (dim_*, fact_*)  ->  kpi_* and dq_*
   (raw text)         wafer_int            wafer_int                      wafer_int                wafer_mart             wafer_mart
```

| Folder | Contents |
|---|---|
| models/sources.yml | The 8 raw staging tables (with freshness and warn-level quality tests) and the control schema wafer_dw |
| models/staging | Trim, cast and parse. No rows removed |
| models/intermediate | `*_validated` = every row plus the first rule it breaks; `*_clean` = rows with no broken rule |
| models/marts | 4 dimensions and 5 facts (star schema) with unique, not_null, relationships and accepted_values tests |
| models/kpi | KPI tables for Power BI and the two data-quality tables |
| tests | 8 singular tests (business rules and reconciliation to the control totals) |
| evidence | Logs of a complete run, the lineage diagram, manifest and catalog |

## One-time setup (PowerShell, in this folder)
```
pip install dbt-mysql
```
1. In MySQL (DBeaver or Workbench) run `sql/06_dbt_schemas.sql` (creates wafer_int and wafer_mart).
2. Load the FULL raw files into staging: set RAW_DIR in `load_staging.py` to the `raw_sources_full` folder, then `python load_staging.py`.
3. Set the MySQL password for dbt:  `$env:DBT_PASSWORD = "your_password"`   (optional: `$env:DBT_USER = "etl_user"`)

## Run
```
dbt debug            --profiles-dir .
dbt source freshness --profiles-dir .
dbt run              --profiles-dir .
dbt test             --profiles-dir .
dbt docs generate    --profiles-dir .
dbt docs serve       --profiles-dir .      # opens the documentation site with the lineage graph
```
Expected: 33 models built; 70 tests with 64 passes and 6 warnings and 0 errors. The 6 warnings are the raw-data problems the source tests are meant to report
(duplicate wafers, missing good units, missing severity, duplicate defect IDs, open maintenance events, missing priority).

## Design notes
- Rows are never deleted silently. `reject_rule` on each `int_*_validated` table says why a row was left out; `dq_rejected_summary` and `dq_row_flow` summarise it.
- Sensor readings that are implausible or missing pressure are kept and flagged (`is_out_of_range`, `is_missing_pressure`).
- `date_key = days since 2026-01-01 x 3 + shift number (A=1, B=2, C=3)`, so no join to dim_date is needed.
- `wafer_dw` (loaded straight from the CSVs) is the control copy. `assert_marts_reconcile_to_control` checks that pipeline rows + rejected rows = control rows.
- KPI assumptions (availability, performance, pro-rated lot targets) are written at the top of each KPI model.
