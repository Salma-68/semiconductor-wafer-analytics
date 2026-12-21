# Semiconductor Wafer Yield and Equipment Analytics

An end-to-end data engineering and analytics project for a semiconductor fab: raw production, defect, sensor, maintenance and order data go in; a governed, tested, automated pipeline and a Power BI dashboard come out.

> Internship project (15 days) at Career Solutions by **Salma Beevi**. All data is **synthetic** (1 Jan to 30 Jun 2026), so no real manufacturing data is exposed.

![Architecture](02_Diagrams/1_architecture.png)

## What it does
Raw files (CSV, Excel, sensor log, JSON API) are loaded as text into MySQL staging, validated and transformed by dbt into a star schema, sensor data is processed by PySpark, the whole run is orchestrated with retries, alerts and audit tables, KPIs are served through an API tested in Postman, and a Power BI dashboard reports them.

## Results at a glance
| | |
|---|---|
| Rows read / clean / rejected | 201,682 / 199,917 / 1,765 (every rejected row keeps the rule it broke) |
| Reconciliation to a control copy of the warehouse | 0 difference on all 5 facts |
| dbt | 33 models, 70 tests: 64 pass, 6 intended warnings, 0 errors; 5 of 5 source freshness checks pass |
| PySpark | 65,485 sensor lines to 65,160 clean readings; Parquet partitioned by date and equipment (5,430 partitions) |
| Early warning | 411 of 432 unplanned failures (95.1%) had a sensor alert in the previous 24 h, median 9.6 h ahead |
| API | 18 Postman requests, 96 tests, 0 failures, average response 24 ms |
| Final yield / OEE | 90.44% / 89.31% |

## Key findings
- **A few tools drive yield loss, not products.** Five tools (WP-03, CC-02, MS-03, CC-04, CP-04) run at 81 to 85% against a 91.8% median; bringing them to the median would recover about 402,600 good units (16.9% of scrap).
- Four of those five tools also rank in the top five for unplanned downtime.
- Contamination is the top defect category (22.9%); 10 of 15 defect types make up 80% of defects.
- The night shift yields about 1.6 points less than the day shift.
- No lot missed a due date, but 613 lots finished under target with no buffer (113 High priority).

## Repository layout
| Folder | Contents |
|---|---|
| `01_Charter_and_Inventory` | Project charter, KPI register, data inventory and dictionary |
| `02_Diagrams` | Architecture, ER diagram, lineage (.drawio, .png, .pdf) |
| `03_SQL` | DDL, staging tables, profiling queries, KPI views |
| `04_Python_Cleaning_EDA` | Loaders, pandas cleaning, EDA, outputs and charts |
| `05_dbt` | dbt Core project (sources, staging, intermediate, marts, KPI models, tests, docs) |
| `06_PySpark` | Sensor processing job and example Parquet output |
| `07_Airflow` | Airflow DAG, equivalent Python orchestrator, logs |
| `08_API_Postman` | Flask KPI API and the Postman collection |
| `09_AWS` | S3 setup and upload scripts, IAM policies, deployment record |
| `10_PowerBI` | DAX measures, build notes, dashboard |
| `11_Final_Report_and_Slides` | Final report and presentation |
| `12_Data` | Raw source files |

## Data model
![ER diagram](02_Diagrams/2_erd.png)

## dbt lineage
![dbt lineage](02_Diagrams/dbt_lineage.png)

## Tech stack
MySQL, Python (pandas, pymysql), dbt Core, PySpark, Apache Airflow (WSL 2), Flask, Postman, AWS S3 and IAM, Power BI, DBeaver, draw.io.

## Run it (Windows, PowerShell)
Set passwords as environment variables; they are never stored in the repository.
```powershell
$env:DB_USER = "root"; $env:DB_PASSWORD = "your_password"; $env:DBT_PASSWORD = $env:DB_PASSWORD
# 1. create schemas and tables: run the .sql files in 03_SQL in DBeaver (schema_v2, 04, 05_staging, 06)
# 2. load raw files into staging
python 04_Python_Cleaning_EDA\load_staging.py          # set RAW_DIR to 12_Data\raw_sources_full
# 3. transform and test
cd 05_dbt\wafer_dbt; dbt run --profiles-dir .; dbt test --profiles-dir .
# 4. sensor processing
python 06_PySpark\spark_sensor_hourly.py --input <sensor_logs.log> --events <maintenance_api_response.json> --out processed
# 5. or run everything with retries, alerts and audit logging
python 07_Airflow\run_pipeline.py --config 07_Airflow\pipeline_config.json
```
Requirements: Python 3.11, Java 17 (for PySpark), MySQL 8, `pip install pandas pymysql pyarrow pyspark==3.5.3 dbt-mysql flask`.

## Limitations
Synthetic data; the 92% lot target is an assumption; on-time completion is 100% because no planned date precedes completion, so "at risk" means under target with zero schedule buffer; utilisation equals availability because no idle-time data exists; control limits are evaluated on the data they were calculated from.

## Author
Salma Beevi
