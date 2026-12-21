# Day 10 - Pipeline orchestration

Two ways to run the same pipeline (same task graph, same retries, same audit tables):

| File | What it is | Where it runs |
|---|---|---|
| `run_pipeline.py` + `pipeline_config.json` | Python orchestrator | **Windows, directly** (use this for your evidence) |
| `dags/wafer_pipeline_daily.py` | Apache Airflow DAG | Linux, WSL 2 or Docker (Airflow does not run natively on Windows) |

```
check_raw_files -> load_staging -> spark_sensor_hourly -----------------------+-> export_powerbi_data
                              \-> dbt_source_freshness -> dbt_run -> dbt_test -/
```
Features: dependencies, parallel tasks, 2 retries with a delay, an alert and skipped downstream tasks when a task keeps failing,
an audit row per task in `wafer_audit.audit_pipeline_run`, every dbt test result in `wafer_audit.audit_dq_result`, one log file per run.
Reruns are safe: staging is truncated and reloaded, dbt rebuilds its tables, Spark overwrites its output, the export overwrites its CSVs.

## Run on Windows (PowerShell, in the day10_pipeline folder)
1. Check the 3 paths in `pipeline_config.json` (raw_dir, spark_job, dbt_project). Use forward slashes. The script tells you which path is wrong.
2. Make sure the audit tables exist (you ran `04_setup_schemas_users.sql` on Day 4) and that Java is on the path (`java -version`).
3. Set the passwords and run:
```
$env:DB_USER = "root"
$env:DB_PASSWORD = 'your_mysql_password'
python run_pipeline.py --config pipeline_config.json --dry-run      # shows the plan and checks the paths
python run_pipeline.py --config pipeline_config.json                # runs everything (about 3 to 5 minutes)
```
4. Error-handling demos (about 30 seconds each):
```
python run_pipeline.py --config pipeline_config.json --only dbt_source_freshness --simulate-failure dbt_source_freshness
python run_pipeline.py --config pipeline_config.json --only dbt_test --simulate-failure dbt_test --always
```
The first fails once and succeeds on the retry. The second fails three times, writes an ALERT and a FAILED audit row.

## Evidence to screenshot / submit
- the terminal of the full run (all tasks SUCCESS) and `pipeline_logs\run_*.log`
- the demo runs and `pipeline_logs\alerts.log`
- DBeaver: `SELECT * FROM wafer_audit.audit_pipeline_run ORDER BY run_id;` and `SELECT status, COUNT(*) FROM wafer_audit.audit_dq_result GROUP BY status;`
- `dags/wafer_pipeline_daily.py` and `evidence/6_airflow_dag_validation.txt`

## Airflow (optional, WSL 2)
```
wsl --install                       # then restart Windows and open "Ubuntu"
python3 -m venv ~/af && source ~/af/bin/activate
pip install "apache-airflow==2.10.5" pymysql --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-2.10.5/constraints-$(python3 -c 'import sys;print(f"{sys.version_info.major}.{sys.version_info.minor}")').txt"
export AIRFLOW_HOME=~/airflow AIRFLOW__CORE__DAGS_FOLDER=/mnt/c/Users/salma/Downloads/"SEMICONDUCTOR PROJECT"/day10_pipeline/dags
export WAFER_PROJECT_DIR=/mnt/c/Users/salma/Downloads/"SEMICONDUCTOR PROJECT"   # adjust to your folder layout
airflow standalone                  # opens the web UI on http://localhost:8080 (password is printed in the terminal)
```
Set the Airflow Variables `db_user` and `db_password` in Admin > Variables, then trigger `wafer_pipeline_daily`.

## What to say in your report
The DAG was validated with Apache Airflow 2.10.5 (it loads without errors, the task graph is as drawn, and two tasks were executed through Airflow's own runner - see evidence/6).
The full run on Windows was executed with the equivalent orchestrator `run_pipeline.py`, because Airflow does not run natively on Windows.
