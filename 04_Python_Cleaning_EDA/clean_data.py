"""Day 6: clean the staging data with pandas and engineer yield, cycle-time and downtime fields.

Reads  : MySQL wafer_staging.* (loaded by load_staging.py) and the dimensions in wafer_dw
Writes : clean_data/*.csv, rejected_rows.csv, cleaning_log.csv, reconciliation.csv
Setup  : pip install pandas pymysql
Run    : python clean_data.py
Nothing is silently dropped: every removed row is written to rejected_rows.csv with the rule it broke.
"""
import json, os
import numpy as np
import pandas as pd
import pymysql

# ---- EDIT THESE ----
HOST = "localhost"
USER = "root"
PASSWORD = "your_password"
OUT_DIR = "clean_data"
# --------------------
os.makedirs(OUT_DIR, exist_ok=True)
conn = pymysql.connect(host=HOST, user=USER, password=PASSWORD)

def read(sql):
    cur = conn.cursor(); cur.execute(sql)
    cols = [c[0] for c in cur.description]; rows = cur.fetchall(); cur.close()
    return pd.DataFrame(rows, columns=cols)

LOG, REJ = [], []
def log(table, step, rows, action):
    LOG.append(dict(table=table, step=step, rows_affected=int(rows), action=action))

def reject(df, table, rule, rawcols):
    if len(df) == 0:
        return
    rec = df[rawcols].apply(lambda r: json.dumps({k: (None if pd.isna(v) else str(v)) for k, v in r.items()}), axis=1)
    REJ.append(pd.DataFrame({"source_table": table, "source_file": df["_source_file"].values,
                             "source_row_number": df["_row_number"].values, "rule_name": rule, "raw_record": rec.values}))

def step(df, cond, rule, table, rawcols, action="rejected"):
    bad = df[cond(df)]
    reject(bad, table, rule, rawcols)
    log(table, rule, len(bad), action)
    return df.drop(bad.index)

# ---------------- dimensions (lookups) ----------------
dim_eq = read("SELECT equipment_key, equipment, process_stage FROM wafer_dw.dim_equipment")
dim_pr = read("SELECT product_key, product FROM wafer_dw.dim_product")
dim_df = read("SELECT defect_key, defect_type, severity FROM wafer_dw.dim_defect")
dim_dt = read("SELECT date_key, `date`, `shift` FROM wafer_dw.dim_date")
dim_dt["date"] = dim_dt["date"].astype(str)
eq_key = dim_eq.set_index("equipment")["equipment_key"]; eq_stage = dim_eq.set_index("equipment")["process_stage"]
pr_key = dim_pr.set_index("product")["product_key"]
dim_df["norm"] = dim_df.defect_type.str.lower().str.replace("-", " ", regex=False)
df_key = dim_df.set_index("norm")["defect_key"]; df_sev = dim_df.set_index("norm")["severity"]
date_key = {(r.date, r.shift): r.date_key for r in dim_dt.itertuples()}
def shift_of(h): return "A" if 6 <= h < 14 else ("B" if 14 <= h < 22 else "C")

# =========================================================
# 1. PRODUCTION
# =========================================================
T = "production"
RAWP = ["lot_no", "wafer_no", "product_code", "tool_id", "stage", "units_in", "good_units", "first_pass_good", "start_time", "end_time", "planned_date"]
p = read("SELECT * FROM wafer_staging.stg_production_system ORDER BY _stg_id")
n_stg_p = len(p)
p["lot_id"] = p.lot_no.str.strip().str.upper(); p["wafer_id"] = p.wafer_no.str.strip().str.upper()
p["tool"] = p.tool_id.str.strip().str.upper(); p["stage_n"] = p.stage.str.strip().str.title()
log(T, "tool_id trimmed and upper-cased", (p.tool_id != p.tool).sum(), "standardised")
log(T, "stage converted to title case", (p.stage != p.stage_n).sum(), "standardised")
p["units_in_n"] = pd.to_numeric(p.units_in); p["good"] = pd.to_numeric(p.good_units); p["fp"] = pd.to_numeric(p.first_pass_good)
p["release_timestamp"] = pd.to_datetime(p.start_time, format="%d-%m-%Y %H:%M")
p["completion_timestamp"] = pd.to_datetime(p.end_time, format="%d-%m-%Y %H:%M")
p["planned_completion_date"] = pd.to_datetime(p.planned_date, format="%d-%b-%y")
log(T, "dates parsed (dd-mm-yyyy HH:MM and dd-Mon-yy)", len(p), "standardised")
all_prod_wafers = set(p.wafer_id)
p = step(p, lambda d: d.duplicated("wafer_id", keep="first"), "duplicate_wafer_no", T, RAWP, "removed (kept first)")
p = step(p, lambda d: d.good.isna(), "good_units_not_null", T, RAWP)
p = step(p, lambda d: d.good > d.units_in_n, "good_units_le_units_in", T, RAWP)
p = step(p, lambda d: d.completion_timestamp < d.release_timestamp, "completion_ge_release", T, RAWP)
p["equipment_key"] = p.tool.map(eq_key); p["product_key"] = p.product_code.str.strip().map(pr_key)
p = step(p, lambda d: d.equipment_key.isna(), "unknown_tool", T, RAWP)
p = step(p, lambda d: d.product_key.isna(), "unknown_product", T, RAWP)
log(T, "stage disagrees with dim_equipment after standardising", (p.stage_n != p.tool.map(eq_stage)).sum(), "checked")
# engineered fields
p["cycle_minutes"] = ((p.completion_timestamp - p.release_timestamp).dt.total_seconds() / 60).round(1)
p["completion_shift"] = p.completion_timestamp.dt.hour.map(shift_of)
p["date_key"] = [date_key[(d, s)] for d, s in zip(p.completion_timestamp.dt.strftime("%Y-%m-%d"), p.completion_shift)]
p["units_in"] = p.units_in_n.astype(int); p["good_units"] = p.good.astype(int); p["first_pass_good_units"] = p.fp.astype(int)
p["yield_pct"] = (p.good_units / p.units_in * 100).round(2)
p["first_pass_yield_pct"] = (p.first_pass_good_units / p.units_in * 100).round(2)
p["scrap_units"] = p.units_in - p.good_units
p["scrap_rate_pct"] = (p.scrap_units / p.units_in * 100).round(2)
cols_p = ["wafer_id", "lot_id", "date_key", "product_key", "equipment_key", "units_in", "good_units", "first_pass_good_units", "cycle_minutes",
          "release_timestamp", "completion_timestamp", "planned_completion_date", "yield_pct", "first_pass_yield_pct", "scrap_units", "scrap_rate_pct", "completion_shift"]
clean_p = p[cols_p].copy()
for c in ("date_key", "product_key", "equipment_key"): clean_p[c] = clean_p[c].astype(int)
clean_p.to_csv(f"{OUT_DIR}/clean_wafer_production.csv", index=False)
clean_wafers = set(clean_p.wafer_id)
log(T, "fields added: cycle_minutes, completion_shift, date_key, yield_pct, first_pass_yield_pct, scrap_units, scrap_rate_pct", len(clean_p), "engineered")

# =========================================================
# 2. DEFECTS
# =========================================================
T = "defect_inspection"
RAWD = ["defect_id", "wafer_no", "defect_type", "x_y", "severity", "count"]
d = read("SELECT * FROM wafer_staging.stg_defect_inspection ORDER BY _stg_id")
n_stg_d = len(d)
d["wafer_id"] = d.wafer_no.str.strip().str.upper(); d["inspection_id"] = d.defect_id.str.extract(r"(\d+)")[0].astype(int)
d = step(d, lambda x: ~x.wafer_id.isin(all_prod_wafers), "wafer_not_in_production", T, RAWD)
d = step(d, lambda x: ~x.wafer_id.isin(clean_wafers), "parent_wafer_rejected", T, RAWD)
d = step(d, lambda x: x.duplicated("inspection_id", keep="first"), "duplicate_defect_id", T, RAWD, "removed (kept first)")
d["norm"] = d.defect_type.str.strip().str.lower().str.replace("-", " ", regex=False)
log(T, "defect_type spelling normalised (case and hyphens)", (~d.defect_type.isin(dim_df.defect_type)).sum(), "standardised")
d["defect_key"] = d.norm.map(df_key)
d = step(d, lambda x: x.defect_key.isna(), "unknown_defect_type", T, RAWD)
d["severity_imputed"] = (d.severity.isna() | (d.severity.str.strip() == "")).astype(int)
d["severity"] = np.where(d.severity_imputed == 1, d.norm.map(df_sev), d.severity)
log(T, "missing severity filled from dim_defect (flag severity_imputed)", d.severity_imputed.sum(), "imputed and flagged")
xy = d.x_y.str.split(",", expand=True).astype(float)
d["x_mm"] = xy[0]; d["y_mm"] = xy[1]; d["defect_count"] = pd.to_numeric(d["count"]).astype(int); d["defect_key"] = d.defect_key.astype(int)
clean_d = d[["inspection_id", "wafer_id", "defect_key", "defect_count", "severity", "x_mm", "y_mm", "severity_imputed"]]
clean_d.to_csv(f"{OUT_DIR}/clean_defect_inspection.csv", index=False)

# =========================================================
# 3. SENSOR READINGS
# =========================================================
T = "sensor_logs"
RAWS = ["raw_line"]
s = read("SELECT * FROM wafer_staging.stg_sensor_logs ORDER BY _stg_id")
n_stg_s = len(s)
s["timestamp"] = pd.to_datetime(s.ts.str.replace("Z", "", regex=False), format="%Y-%m-%dT%H:%M:%S")
s["equipment_key"] = s.tool.str.strip().str.upper().map(eq_key)
s = step(s, lambda x: x.equipment_key.isna(), "unknown_tool", T, RAWS)
tc = pd.to_numeric(s.temp_c, errors="coerce"); tf = pd.to_numeric(s.temp_f, errors="coerce")
s["temp_converted_from_f"] = (tc.isna() & tf.notna()).astype(int)
s["temperature"] = tc.where(tc.notna(), ((tf - 32) * 5 / 9)).round(2)
s["pressure"] = pd.to_numeric(s.press_kpa, errors="coerce"); s["vibration"] = pd.to_numeric(s.vib_mms, errors="coerce")
log(T, "temperature converted from Fahrenheit to Celsius", s.temp_converted_from_f.sum(), "standardised units")
s["is_missing_pressure"] = s.pressure.isna().astype(int)
log(T, "pressure missing ('NA'); kept as NULL with flag is_missing_pressure", s.is_missing_pressure.sum(), "flagged (not removed)")
oor = (s.temperature < -50) | (s.temperature > 200) | (s.pressure < 50) | (s.pressure > 150) | (s.vibration < 0) | (s.vibration > 10)
s["is_out_of_range"] = oor.astype(int)
log(T, "reading outside engineering range; kept with flag is_out_of_range", s.is_out_of_range.sum(), "flagged (not removed)")
s = s.sort_values(["equipment_key", "timestamp", "_stg_id"])
s = step(s, lambda x: x.duplicated(["equipment_key", "timestamp"], keep="first"), "duplicate_reading", T, RAWS, "removed (kept first)")
clean_s = s[["equipment_key", "timestamp", "temperature", "pressure", "vibration", "temp_converted_from_f", "is_missing_pressure", "is_out_of_range"]].copy()
clean_s["equipment_key"] = clean_s.equipment_key.astype(int)
clean_s.to_csv(f"{OUT_DIR}/clean_sensor_readings.csv", index=False)

# =========================================================
# 4. MAINTENANCE EVENTS
# =========================================================
T = "maintenance_api"
RAWE = ["event_id", "tool", "failure_type", "type", "start_time", "end_time", "action"]
e = read("SELECT * FROM wafer_staging.stg_maintenance_api ORDER BY _stg_id")
n_stg_e = len(e)
e["event_start"] = pd.to_datetime(e.start_time.str.replace("Z", "", regex=False), format="%Y-%m-%dT%H:%M:%S")
e["event_end"] = pd.to_datetime(e.end_time.str.replace("Z", "", regex=False), format="%Y-%m-%dT%H:%M:%S")
e["equipment_key"] = e.tool.str.strip().str.upper().map(eq_key)
e = step(e, lambda x: x.equipment_key.isna(), "unknown_tool", T, RAWE)
e = step(e, lambda x: x.event_end.isna(), "open_event_held", T, RAWE, "held back until end_time arrives")
e = step(e, lambda x: x.event_end < x.event_start, "event_end_ge_start", T, RAWE)
e["event_id_n"] = e.event_id.str.extract(r"(\d+)")[0].astype(int)
e["failure_code"] = e.failure_type.fillna("NONE")
e["downtime_minutes"] = ((e.event_end - e.event_start).dt.total_seconds() / 60).astype(int)
e["repair_hours"] = (e.downtime_minutes / 60).round(2)
clean_e = e.drop(columns=["event_id"]).rename(columns={"event_id_n": "event_id", "type": "event_type"})[["event_id", "equipment_key", "event_type", "event_start", "event_end", "downtime_minutes", "failure_code", "action", "repair_hours"]].copy()
clean_e["equipment_key"] = clean_e.equipment_key.astype(int)
clean_e.to_csv(f"{OUT_DIR}/clean_equipment_events.csv", index=False)
log(T, "fields added: downtime_minutes, repair_hours; null failure_type set to NONE", len(clean_e), "engineered")

# =========================================================
# 5. ORDERS (plus lot-level delivery fields)
# =========================================================
T = "orders_targets"
RAWO = ["order_no", "lot_no", "customer", "product_code", "due_date", "target_qty", "priority"]
o = read("SELECT * FROM wafer_staging.stg_orders_targets ORDER BY _stg_id")
n_stg_o = len(o)
o["order_id"] = o.order_no.str.strip(); o["lot_id"] = o.lot_no.str.strip().str.upper()
o["product_key"] = o.product_code.str.strip().map(pr_key)
o = step(o, lambda x: x.duplicated("order_id", keep="first"), "duplicate_order_no", T, RAWO, "removed (kept first)")
o = step(o, lambda x: x.product_key.isna(), "unknown_product", T, RAWO)
o = step(o, lambda x: ~x.lot_id.isin(set(clean_p.lot_id)), "lot_not_in_production", T, RAWO)
o["priority_missing"] = (o.priority.isna() | (o.priority.str.strip() == "")).astype(int)
o["priority"] = np.where(o.priority_missing == 1, "Unassigned", o.priority)
log(T, "missing priority set to 'Unassigned' (flag priority_missing)", o.priority_missing.sum(), "flagged")
o["due_date"] = pd.to_datetime(o.due_date, format="%d/%m/%Y"); o["target_qty"] = pd.to_numeric(o.target_qty).astype(int)
lots = clean_p.groupby("lot_id").agg(lot_completed_at=("completion_timestamp", "max"), actual_good_units=("good_units", "sum"), wafers_in_lot=("wafer_id", "count")).reset_index()
o = o.merge(lots, on="lot_id", how="left")
o["target_variance"] = o.actual_good_units - o.target_qty
o["is_on_time"] = (o.lot_completed_at.dt.normalize() <= o.due_date).astype(int)
o["days_late"] = np.maximum(0, (o.lot_completed_at.dt.normalize() - o.due_date).dt.days)
clean_o = o[["order_id", "lot_id", "customer", "product_key", "due_date", "target_qty", "priority", "priority_missing", "lot_completed_at", "wafers_in_lot", "actual_good_units", "target_variance", "is_on_time", "days_late"]].copy()
clean_o["product_key"] = clean_o.product_key.astype(int)
clean_o.to_csv(f"{OUT_DIR}/clean_orders.csv", index=False)
log(T, "fields added: lot_completed_at, actual_good_units, target_variance, is_on_time, days_late", len(clean_o), "engineered")

# ---------------- rejected rows and log ----------------
rej = pd.concat(REJ, ignore_index=True) if REJ else pd.DataFrame(columns=["source_table", "source_file", "source_row_number", "rule_name", "raw_record"])
rej.to_csv(f"{OUT_DIR}/rejected_rows.csv", index=False)
pd.DataFrame(LOG).to_csv(f"{OUT_DIR}/cleaning_log.csv", index=False)

# =========================================================
# 6. RECONCILIATION
# =========================================================
R = []
def rec(check, compared, mismatches, note=""):
    R.append(dict(check=check, compared=int(compared), mismatches=int(mismatches), status="PASS" if mismatches == 0 else "REVIEW", note=note))
# row flow: staging = rejected/removed + clean
for name, n_stg, n_clean in (("production", n_stg_p, len(clean_p)), ("defect_inspection", n_stg_d, len(clean_d)), ("sensor_logs", n_stg_s, len(clean_s)), ("maintenance_api", n_stg_e, len(clean_e)), ("orders_targets", n_stg_o, len(clean_o))):
    n_rej = int((rej.source_table == name).sum())
    rec(f"row flow {name}: staging rows = removed/held + clean rows", n_stg, n_stg - (n_rej + n_clean), f"staging {n_stg}, removed/held {n_rej}, clean {n_clean}")
# compare with the marts (possible only because the sample was derived from the mart)
def num(x): return pd.to_numeric(x)
mp = read("SELECT * FROM wafer_dw.fact_wafer_production WHERE completion_timestamp >= '2026-01-01' AND completion_timestamp < '2026-01-08'")
m = clean_p.merge(mp, on="wafer_id", suffixes=("", "_mart"))
rec("wafers found in mart", len(clean_p), len(clean_p) - len(m))
for c in ("lot_id", "date_key", "product_key", "equipment_key", "units_in", "good_units", "first_pass_good_units"):
    rec(f"production {c} equals mart", len(m), (m[c].astype(str) != m[c + "_mart"].astype(str)).sum())
rec("production completion_timestamp equals mart", len(m), (m.completion_timestamp != pd.to_datetime(m.completion_timestamp_mart)).sum())
rec("production release_timestamp within 60 seconds of mart", len(m), ((m.release_timestamp - pd.to_datetime(m.release_timestamp_mart)).abs() >= pd.Timedelta(seconds=60)).sum(), "source system keeps minutes only")
rec("production cycle_minutes within 1 minute of mart", len(m), ((m.cycle_minutes - num(m.cycle_minutes_mart)).abs() > 1.0).sum(), "precision limit of minute-level timestamps")
rec("production total good_units equals mart", 1, int(m.good_units.sum() != m.good_units_mart.sum()), f"clean {m.good_units.sum():,} vs mart {m.good_units_mart.astype(int).sum():,}")
md = read("SELECT * FROM wafer_dw.fact_defect_inspection")
md = clean_d.merge(md, on="inspection_id", suffixes=("", "_mart"))
rec("defect rows found in mart", len(clean_d), len(clean_d) - len(md))
for c in ("wafer_id", "defect_key", "defect_count", "severity"):
    rec(f"defect {c} equals mart", len(md), (md[c].astype(str) != md[c + "_mart"].astype(str)).sum())
rec("defect x_mm / y_mm equal mart", len(md), ((md.x_mm - num(md.x_mm_mart)).abs() > 0.005).sum() + ((md.y_mm - num(md.y_mm_mart)).abs() > 0.005).sum())
ms = read("SELECT equipment_key, `timestamp`, temperature, pressure, vibration FROM wafer_dw.fact_sensor_reading WHERE `timestamp` >= '2026-01-01' AND `timestamp` < '2026-01-08'")
ms["timestamp"] = pd.to_datetime(ms["timestamp"])
ok = clean_s[(clean_s.is_out_of_range == 0) & (clean_s.is_missing_pressure == 0)]
mm = ok.merge(ms, on=["equipment_key", "timestamp"], suffixes=("", "_mart"))
rec("sensor readings found in mart (unflagged rows)", len(ok), len(ok) - len(mm))
rec("sensor temperature equals mart within 0.01 C (incl. converted F)", len(mm), ((mm.temperature - num(mm.temperature_mart)).abs() > 0.01).sum())
rec("sensor pressure and vibration equal mart", len(mm), ((mm.pressure - num(mm.pressure_mart)).abs() > 0.01).sum() + ((mm.vibration - num(mm.vibration_mart)).abs() > 0.001).sum())
me = read("SELECT * FROM wafer_dw.fact_equipment_event")
me = clean_e.merge(me, on="event_id", suffixes=("", "_mart"))
rec("events found in mart", len(clean_e), len(clean_e) - len(me))
for c in ("equipment_key", "event_type", "downtime_minutes", "failure_code", "action"):
    rec(f"event {c} equals mart", len(me), (me[c].astype(str) != me[c + "_mart"].astype(str)).sum())
mo = read("SELECT * FROM wafer_dw.fact_order_target")
mo = clean_o.merge(mo, on="order_id", suffixes=("", "_mart"))
rec("orders found in mart", len(clean_o), len(clean_o) - len(mo))
for c in ("lot_id", "product_key", "target_qty"):
    rec(f"order {c} equals mart", len(mo), (mo[c].astype(str) != mo[c + "_mart"].astype(str)).sum())
rec("order due_date equals mart", len(mo), (mo.due_date != pd.to_datetime(mo.due_date_mart)).sum())
rec("order priority equals mart (where not missing)", int((mo.priority_missing == 0).sum()), (mo[mo.priority_missing == 0].priority != mo[mo.priority_missing == 0].priority_mart).sum())
pd.DataFrame(R).to_csv(f"{OUT_DIR}/reconciliation.csv", index=False)

print("CLEANING LOG"); print(pd.DataFrame(LOG).to_string(index=False))
print("\nREJECTED / REMOVED BY RULE"); print(rej.groupby(["source_table", "rule_name"]).size().to_string())
print("\nRECONCILIATION"); print(pd.DataFrame(R)[["check", "compared", "mismatches", "status"]].to_string(index=False))
print("\nClean files written to", OUT_DIR)
