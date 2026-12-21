"""Load the wafer CSVs into MySQL (database: wafer_dw).

Setup:  pip install pandas pymysql
Run:    python load_data.py
"""
import pandas as pd
import pymysql

# ---- EDIT THESE ----
HOST = "localhost"
USER = "root"
PASSWORD = "your_password"
CSV_DIR = "wafer_datasets"      # folder containing the 8 CSV files
# --------------------

# Dimensions first, then facts (wafer production before defect inspection)
TABLES = [
    "dim_date", "dim_product", "dim_equipment", "dim_defect",
    "fact_wafer_production", "fact_defect_inspection",
    "fact_equipment_event", "fact_sensor_reading", "fact_order_target",
]
CHUNK = 5000

conn = pymysql.connect(host=HOST, user=USER, password=PASSWORD, database="wafer_dw")
cur = conn.cursor()

for table in TABLES:
    df = pd.read_csv(f"{CSV_DIR}/{table}.csv")
    cols = ", ".join(f"`{c}`" for c in df.columns)
    placeholders = ", ".join(["%s"] * len(df.columns))
    sql = f"INSERT INTO {table} ({cols}) VALUES ({placeholders})"

    rows = df.astype(object).where(df.notna(), None).values.tolist()
    for i in range(0, len(rows), CHUNK):
        cur.executemany(sql, rows[i:i + CHUNK])
    conn.commit()
    print(f"{table}: loaded {len(rows):,} rows")

cur.close()
conn.close()
print("Done.")
