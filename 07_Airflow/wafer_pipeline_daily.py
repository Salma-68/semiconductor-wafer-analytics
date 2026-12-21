"""Airflow DAG for the wafer analytics pipeline (the same task graph as run_pipeline.py).

  check_raw_files >> load_staging >> [ spark_sensor_hourly , dbt_source_freshness >> dbt_run >> dbt_test ] >> export_powerbi_data

Retries : 2 retries per task, 2 minutes apart. Alerts: failure callback writes alerts.log and an audit row (add email/Teams here if needed).
Reruns  : idempotent. Staging is truncated and reloaded, dbt rebuilds its tables, Spark overwrites its output, the export overwrites its CSVs.
Config  : set these environment variables (or Airflow Variables) on the Airflow machine:
          WAFER_PROJECT_DIR, WAFER_RAW_DIR, WAFER_DBT_DIR, WAFER_LOAD_STAGING, WAFER_SPARK_JOB, WAFER_EXPORT_SCRIPT, WAFER_PROCESSED_DIR,
          WAFER_POWERBI_DIR, WAFER_PYTHON, WAFER_DBT, DB_HOST, DB_USER, DB_PASSWORD  (airflow_wsl_setup.sh writes them for you)
Windows : Airflow does not run natively on Windows. Use WSL 2 or Docker (see README). run_pipeline.py is the Windows-friendly equivalent.
"""
import os
from datetime import datetime, timedelta
from pathlib import Path

import pymysql
from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.python import PythonOperator

PROJECT = os.environ.get("WAFER_PROJECT_DIR", "/opt/airflow/project")
RAW = os.environ.get("WAFER_RAW_DIR", f"{PROJECT}/raw_sources_full")
PROCESSED = os.environ.get("WAFER_PROCESSED_DIR", f"{PROJECT}/processed")
POWERBI = os.environ.get("WAFER_POWERBI_DIR", f"{PROJECT}/powerbi_data")
DBT_DIR = os.environ.get("WAFER_DBT_DIR", f"{PROJECT}/wafer_dbt")
PY = os.environ.get("WAFER_PYTHON", "python")          # python of the "tools" environment (pandas, pyspark ...)
DBT = os.environ.get("WAFER_DBT", "dbt")               # dbt executable of the tools environment
LOAD_STAGING = os.environ.get("WAFER_LOAD_STAGING", f"{PROJECT}/day10_pipeline/scripts/load_staging.py")
SPARK_JOB = os.environ.get("WAFER_SPARK_JOB", f"{PROJECT}/pyspark/spark_sensor_hourly.py")
EXPORT = os.environ.get("WAFER_EXPORT_SCRIPT", f"{PROJECT}/day10_pipeline/scripts/export_for_powerbi.py")
ENV = {"DB_HOST": os.environ.get("DB_HOST", "localhost"), "RAW_DIR": RAW, "PROCESSED_DIR": PROCESSED, "POWERBI_DIR": POWERBI, "DBT_PROFILES_DIR": DBT_DIR,
       "DB_USER": "{{ var.value.get('db_user', 'root') }}", "DB_PASSWORD": "{{ var.value.get('db_password', '') }}",
       "DBT_USER": "{{ var.value.get('db_user', 'root') }}", "DBT_PASSWORD": "{{ var.value.get('db_password', '') }}"}


def _audit(context, status, error=None):
    """Write one row to wafer_audit.audit_pipeline_run for this task attempt."""
    ti = context["task_instance"]
    try:
        conn = pymysql.connect(host=os.environ.get("DB_HOST", "localhost"), user=os.environ.get("DB_USER", "root"),
                               password=os.environ.get("DB_PASSWORD", ""), database="wafer_audit", autocommit=True)
        with conn.cursor() as cur:
            cur.execute("insert into audit_pipeline_run (dag_id, task_id, source_name, started_at, finished_at, status, error_message) values (%s,%s,%s,%s,%s,%s,%s)",
                        (ti.dag_id, ti.task_id, f"try {ti.try_number}", ti.start_date.replace(tzinfo=None), datetime.utcnow(), status, (error or "")[:2000] or None))
        conn.close()
    except Exception as e:  # auditing must never break the pipeline
        print(f"audit not written: {e}")


def on_success(context):
    _audit(context, "SUCCESS")


def on_failure(context):
    msg = f"{context['task_instance'].dag_id}.{context['task_instance'].task_id} failed: {context.get('exception')}"
    _audit(context, "FAILED", str(context.get("exception")))
    with open(os.path.join(PROJECT, "alerts.log"), "a", encoding="utf-8") as f:
        f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S}  {msg}\n")   # replace with an email or Teams alert if needed


def check_raw_files():
    need = ["production_system_export.csv", "defect_inspection.xlsx", "sensor_logs.log", "maintenance_api_response.json", "master_data.xlsx", "orders_targets.xlsx"]
    missing = [f for f in need if not Path(RAW, f).is_file() or Path(RAW, f).stat().st_size == 0]
    if missing:
        raise FileNotFoundError("Missing or empty raw files: " + ", ".join(missing))


default_args = {"owner": "salma", "retries": 2, "retry_delay": timedelta(minutes=2), "execution_timeout": timedelta(minutes=30),
                "on_success_callback": on_success, "on_failure_callback": on_failure}

with DAG(dag_id="wafer_pipeline_daily", description="Raw files -> MySQL staging -> PySpark and dbt -> Power BI export",
         start_date=datetime(2026, 1, 1), schedule="0 6 * * *", catchup=False, max_active_runs=1, default_args=default_args,
         tags=["wafer", "dbt", "spark"]) as dag:

    t_check = PythonOperator(task_id="check_raw_files", python_callable=check_raw_files)
    t_load = BashOperator(task_id="load_staging", bash_command=f'"{PY}" "{LOAD_STAGING}"', env=ENV, append_env=True)
    t_spark = BashOperator(task_id="spark_sensor_hourly", append_env=True, env=ENV,
        bash_command=f'"{PY}" "{SPARK_JOB}" --input "{RAW}/sensor_logs.log" --events "{RAW}/maintenance_api_response.json" --out "{PROCESSED}"')
    t_fresh = BashOperator(task_id="dbt_source_freshness", bash_command=f'cd "{DBT_DIR}" && "{DBT}" source freshness --profiles-dir .', env=ENV, append_env=True)
    t_run = BashOperator(task_id="dbt_run", bash_command=f'cd "{DBT_DIR}" && "{DBT}" run --profiles-dir .', env=ENV, append_env=True)
    t_test = BashOperator(task_id="dbt_test", bash_command=f'cd "{DBT_DIR}" && "{DBT}" test --profiles-dir .', env=ENV, append_env=True)
    t_export = BashOperator(task_id="export_powerbi_data", bash_command=f'"{PY}" "{EXPORT}" "{POWERBI}"', env=ENV, append_env=True)

    t_check >> t_load >> [t_spark, t_fresh]
    t_fresh >> t_run >> t_test
    [t_test, t_spark] >> t_export
