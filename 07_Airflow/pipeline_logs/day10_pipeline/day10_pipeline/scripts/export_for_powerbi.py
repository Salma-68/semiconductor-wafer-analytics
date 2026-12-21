"""Exports the pipeline output to CSV files for Power BI (Get data > Folder / Text-CSV).

Reads  : MySQL wafer_mart (dbt marts), wafer_audit (pipeline audit) and, if present, the PySpark sensor_hourly Parquet
Writes : one CSV per table into the output folder, plus refresh_info.csv (time of this refresh)
Env    : DB_HOST, DB_USER, DB_PASSWORD (same as the other scripts); optional PROCESSED_DIR and POWERBI_DIR
Setup  : pip install pandas pymysql pyarrow
"""
import os, sys, warnings
from datetime import datetime
from pathlib import Path
import pandas as pd
import pymysql

warnings.filterwarnings("ignore", message="pandas only supports SQLAlchemy")
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else os.environ.get("POWERBI_DIR", "powerbi_data"))
PROCESSED = Path(os.environ.get("PROCESSED_DIR", "processed"))
OUT.mkdir(parents=True, exist_ok=True)
conn = pymysql.connect(host=os.environ.get("DB_HOST", "localhost"), user=os.environ.get("DB_USER", "root"), password=os.environ.get("DB_PASSWORD", ""))

MART = ["dim_date", "dim_product", "dim_equipment", "dim_defect", "fact_wafer_production", "fact_defect_inspection", "fact_equipment_event",
        "fact_sensor_reading", "fact_order_target", "kpi_production_summary", "kpi_defect_density", "kpi_equipment_daily", "kpi_lot_delivery",
        "dq_row_flow", "dq_rejected_summary"]
AUDIT = ["audit_pipeline_run", "audit_dq_result"]
total = 0
for schema, tables in (("wafer_mart", MART), ("wafer_audit", AUDIT)):
    for t in tables:
        df = pd.read_sql(f"select * from {schema}.{t}", conn)
        if t == "fact_equipment_event": df["event_date"] = pd.to_datetime(df["event_start"]).dt.date     # plain date for the Calendar relationship
        if t == "kpi_lot_delivery": df["completed_date"] = pd.to_datetime(df["completed_at"]).dt.date
        df.to_csv(OUT / f"{t}.csv", index=False); total += len(df)
        print(f"{t}: {len(df):,} rows")
hourly = PROCESSED / "sensor_hourly"
if hourly.exists():
    import pyarrow.dataset as ds
    df = ds.dataset(str(hourly), format="parquet", partitioning="hive").to_table().to_pandas()
    df.to_csv(OUT / "sensor_hourly.csv", index=False); total += len(df); print(f"sensor_hourly (PySpark output): {len(df):,} rows")
else:
    print("sensor_hourly: processed folder not found, skipped")
pd.DataFrame({"refreshed_at": [datetime.now().strftime("%Y-%m-%d %H:%M:%S")]}).to_csv(OUT / "refresh_info.csv", index=False)
print(f"Done: {total:,} rows written to {OUT.resolve()}")
