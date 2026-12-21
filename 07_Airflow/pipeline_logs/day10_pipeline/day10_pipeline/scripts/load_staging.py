"""Load the raw source files into the MySQL staging schema (wafer_staging).

Setup:  pip install pandas pymysql openpyxl
Run:    python load_staging.py
Each run truncates and reloads the staging tables, so reruns never duplicate rows.
"""
import json, os
from datetime import date
import pandas as pd
import pymysql

# ---- EDIT THESE ----
HOST = os.environ.get("DB_HOST", "localhost")
USER = os.environ.get("DB_USER", "root")                 # or etl_user
PASSWORD = os.environ.get("DB_PASSWORD", "your_password")
RAW_DIR = os.environ.get("RAW_DIR", "raw_sources")       # folder holding the 6 raw files
# --------------------

TODAY = date.today().isoformat()
conn = pymysql.connect(host=HOST, user=USER, password=PASSWORD, database="wafer_staging")
cur = conn.cursor()

def clean(v):
    return None if pd.isna(v) else str(v)

def load(table, source_file, columns, rows):
    cur.execute(f"TRUNCATE TABLE {table}")
    cols = ", ".join(f"`{c}`" for c in columns + ["_source_file", "_row_number", "_ingestion_date"])
    sql = f"INSERT INTO {table} ({cols}) VALUES ({', '.join(['%s'] * (len(columns) + 3))})"
    data = [list(r) + [source_file, n, TODAY] for n, r in enumerate(rows, start=2)]
    for i in range(0, len(data), 5000):
        cur.executemany(sql, data[i:i + 5000])
    conn.commit()
    print(f"{table}: loaded {len(data):,} rows from {source_file}")

def from_frame(df, rename):
    df = df.rename(columns=rename)
    cols = list(rename.values())
    return cols, [[clean(v) for v in row] for row in df[cols].itertuples(index=False)]

# 1) production system export (CSV) - read everything as text so nothing is changed
df = pd.read_csv(f"{RAW_DIR}/production_system_export.csv", dtype=str)
cols, rows = from_frame(df, {c: c.lower() for c in df.columns})
load("stg_production_system", "production_system_export.csv", cols, rows)

# 2) defect inspection (Excel)
df = pd.read_excel(f"{RAW_DIR}/defect_inspection.xlsx", dtype=str)
cols, rows = from_frame(df, {c: c.lower() for c in df.columns})
load("stg_defect_inspection", "defect_inspection.xlsx", cols, rows)

# 3) sensor logs (pipe-delimited key=value text)
rows = []
with open(f"{RAW_DIR}/sensor_logs.log") as f:
    for line in f:
        line = line.rstrip("\n")
        if not line:
            continue
        parts = [p for p in line.split("|")]
        kv = {p.split("=", 1)[0]: p.split("=", 1)[1] for p in parts[1:] if "=" in p}
        rows.append([line, parts[0], kv.get("TOOL"), kv.get("TEMP_C"), kv.get("TEMP_F"), kv.get("PRESS_KPA"), kv.get("VIB_MMS")])
# the sensor log has no header row, so row numbers start at line 1
cur.execute("TRUNCATE TABLE stg_sensor_logs")
sql = ("INSERT INTO stg_sensor_logs (raw_line, ts, tool, temp_c, temp_f, press_kpa, vib_mms, _source_file, _row_number, _ingestion_date) "
       "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)")
data = [r + ["sensor_logs.log", n, TODAY] for n, r in enumerate(rows, start=1)]
for i in range(0, len(data), 5000):
    cur.executemany(sql, data[i:i + 5000])
conn.commit()
print(f"stg_sensor_logs: loaded {len(data):,} rows from sensor_logs.log")

# 4) maintenance API response (JSON)
with open(f"{RAW_DIR}/maintenance_api_response.json") as f:
    events = json.load(f)["events"]
rows = [[e.get("event_id"), e.get("tool"), e.get("failure_type"), e.get("type"), e.get("start_time"), e.get("end_time"), e.get("action")] for e in events]
cur.execute("TRUNCATE TABLE stg_maintenance_api")
sql = ("INSERT INTO stg_maintenance_api (event_id, tool, failure_type, `type`, start_time, end_time, action, _source_file, _row_number, _ingestion_date) "
       "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)")
data = [r + ["maintenance_api_response.json", n, TODAY] for n, r in enumerate(rows, start=1)]
cur.executemany(sql, data); conn.commit()
print(f"stg_maintenance_api: loaded {len(data):,} rows from maintenance_api_response.json")

# 5) master data (Excel, three sheets)
for sheet, table, rename in [
    ("Equipment", "stg_master_equipment", {"TOOL_KEY": "tool_key", "TOOL_ID": "tool_id", "TOOL_TYPE": "tool_type", "PROCESS_STAGE": "process_stage", "FAB_AREA": "fab_area"}),
    ("Products", "stg_master_products", {"PRODUCT_KEY": "product_key", "PRODUCT_CODE": "product_code", "TECH_NODE": "tech_node", "PACKAGE": "package", "SEGMENT": "segment"}),
    ("Defect Types", "stg_master_defects", {"DEFECT_KEY": "defect_key", "DEFECT_TYPE": "defect_type", "CATEGORY": "category", "SEVERITY": "severity", "PROBABLE_CAUSE": "probable_cause"}),
]:
    df = pd.read_excel(f"{RAW_DIR}/master_data.xlsx", sheet_name=sheet, dtype=str)
    cols, rows = from_frame(df, rename)
    load(table, f"master_data.xlsx ({sheet})", cols, rows)

# 6) orders and targets (Excel)
df = pd.read_excel(f"{RAW_DIR}/orders_targets.xlsx", dtype=str)
cols, rows = from_frame(df, {c: c.lower() for c in df.columns})
load("stg_orders_targets", "orders_targets.xlsx", cols, rows)

cur.close(); conn.close()
print("Done.")
