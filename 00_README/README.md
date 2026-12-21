# Semiconductor Wafer Yield and Equipment Analytics - submission

Intern: Salma Beevi | Career Solutions | 15-day project

| Folder | Brief deliverable | Evidence in this folder |
|---|---|---|
| 01_Charter_and_Inventory | 1 Project charter, scope, KPI definitions, source inventory | Excel workbooks |
| 02_Diagrams | 2 Architecture, ERD, lineage | .drawio and exported PNG/PDF |
| 03_SQL | 3 DDL, DML, views, indexes, analytical queries | .sql files and the profiling report |
| 04_Python_Cleaning_EDA | 4 Python/pandas cleaning and EDA | .py scripts, clean data output, charts |
| 05_dbt | 5 dbt project with sources, models, tests, documentation | wafer_dbt project and evidence logs |
| 06_PySpark | 6 PySpark job and partitioned outputs | script, run summary, example Parquet partition |
| 07_Airflow | 7 Airflow DAG with execution evidence and error handling | DAG, orchestrator, logs, screenshots |
| 08_API_Postman | 8 Postman collection and test results | API code, collection, run report |
| 09_AWS | 9 AWS deployment notes, S3 structure, IAM design | scripts, policies, deployment record |
| 10_PowerBI | 10 Power BI report, semantic model, DAX | .pbix, measures.dax, dashboard export |
| 11_Final_Report_and_Slides | 11 Final report, findings, recommendations, presentation | PDF report and slides |
| 12_Data | Input data | raw source files |

Run order: schema and staging load -> profiling -> cleaning and EDA -> dbt -> PySpark -> pipeline (Airflow or run_pipeline.py) -> Power BI refresh.
Passwords and keys are not included: set DB_PASSWORD and DBT_PASSWORD as environment variables.
