"""Day 11: lightweight KPI and pipeline-status API (Flask) over the dbt marts in MySQL (schema wafer_mart).

Setup : pip install flask pymysql cryptography
Run   : $env:API_KEY = "choose-a-long-random-key"; $env:DB_USER = "bi_reader"; $env:DB_PASSWORD = "..."; python app.py
Docs  : see README.md. Every /api/v1 call needs the header  X-API-Key: <API_KEY>.
"""
import hmac, os, re, time
from datetime import date, datetime
from decimal import Decimal
import pymysql
from flask import Flask, g, jsonify, request

app = Flask(__name__)
app.json.sort_keys = False
API_KEY = os.environ.get("API_KEY", "")
DB = dict(
    host=os.environ.get("DB_HOST", "localhost"),
    user=os.environ.get("DB_USER", "root"),
    password=os.environ.get("DB_PASSWORD", ""),
    database=os.environ.get("DB_NAME", "wafer_mart"),
    port=int(os.environ.get("DB_PORT", "3306")),
    cursorclass=pymysql.cursors.DictCursor,
    ssl_ca="/etc/ssl/certs/ca-certificates.crt",
    ssl_verify_cert=True,
    ssl_verify_identity=True
)
if not API_KEY:
    raise SystemExit("Set the API_KEY environment variable before starting the API.")

# ---------------- helpers ----------------
class ApiError(Exception):
    def __init__(self, status, code, message): self.status, self.code, self.message = status, code, message

def clean(v):
    if isinstance(v, Decimal): return float(v)
    if isinstance(v, (datetime, date)): return v.isoformat(sep=" ") if isinstance(v, datetime) else v.isoformat()
    return v

def query(sql, args=()):
    conn = pymysql.connect(**DB)
    try:
        with conn.cursor() as cur:
            cur.execute(sql, args)
            return [{k: clean(v) for k, v in row.items()} for row in cur.fetchall()]
    finally:
        conn.close()

def ok(data, **meta):
    meta["elapsed_ms"] = round((time.perf_counter() - g.t0) * 1000, 1)
    return jsonify({"data": data, "meta": meta})

def p_date(name):
    v = request.args.get(name)
    if v is None: return None
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", v): raise ApiError(400, "invalid_parameter", f"'{name}' must be a date in YYYY-MM-DD format")
    try: datetime.strptime(v, "%Y-%m-%d")
    except ValueError: raise ApiError(400, "invalid_parameter", f"'{name}' is not a real calendar date")
    return v

def p_range():
    a, b = p_date("from"), p_date("to")
    if a and b and a > b: raise ApiError(400, "invalid_parameter", "'from' must not be after 'to'")
    return a, b

def p_int(name, default, lo, hi):
    v = request.args.get(name)
    if v is None: return default
    if not re.fullmatch(r"-?\d+", v) or not lo <= int(v) <= hi: raise ApiError(400, "invalid_parameter", f"'{name}' must be an integer between {lo} and {hi}")
    return int(v)

def p_choice(name, choices):
    v = request.args.get(name)
    if v is not None and v not in choices: raise ApiError(400, "invalid_parameter", f"'{name}' must be one of: {', '.join(choices)}")
    return v

def exists(table, col, value, label):
    if not query(f"select 1 from {table} where {col} = %s limit 1", (value,)):
        raise ApiError(404, "not_found", f"{label} '{value}' was not found")

def ratio(a, b, scale=100, nd=2): return round(float(a) / float(b) * scale, nd) if b else None

# ---------------- request hooks ----------------
@app.before_request
def before():
    g.t0 = time.perf_counter()
    if request.path == "/health": return
    key = request.headers.get("X-API-Key", "")
    if not key: raise ApiError(401, "missing_api_key", "Send your key in the X-API-Key header")
    if not hmac.compare_digest(key.encode(), API_KEY.encode()): raise ApiError(401, "invalid_api_key", "The API key is not valid")

@app.after_request
def after(resp):
    resp.headers["X-Response-Time-ms"] = str(round((time.perf_counter() - getattr(g, "t0", time.perf_counter())) * 1000, 1))
    return resp

@app.errorhandler(ApiError)
def api_error(e): return jsonify({"error": {"code": e.code, "message": e.message}}), e.status
@app.errorhandler(404)
def nf(e): return jsonify({"error": {"code": "not_found", "message": "Unknown endpoint"}}), 404
@app.errorhandler(405)
def na(e): return jsonify({"error": {"code": "method_not_allowed", "message": "Only GET is supported"}}), 405
@app.errorhandler(pymysql.MySQLError)
def dberr(e): return jsonify({"error": {"code": "database_unavailable", "message": "The database could not be reached"}}), 503
@app.errorhandler(Exception)
def boom(e): return jsonify({"error": {"code": "internal_error", "message": "Unexpected error"}}), 500

# ---------------- endpoints ----------------
@app.get("/health")
def health():
    try: query("select 1 as ok"); db = "up"
    except Exception: db = "down"
    return jsonify({"status": "ok" if db == "up" else "degraded", "database": db, "time": datetime.utcnow().isoformat(timespec="seconds") + "Z"}), (200 if db == "up" else 503)

@app.get("/api/v1/kpis/summary")
def kpi_summary():
    d1, d2 = p_range(); shift = p_choice("shift", ["A", "B", "C"]); product = request.args.get("product"); equipment = request.args.get("equipment")
    if product: exists("dim_product", "product", product, "product")
    if equipment: exists("dim_equipment", "equipment", equipment, "equipment")
    where, args = ["1=1"], []
    for cond, val in (("d.`date` >= %s", d1), ("d.`date` <= %s", d2), ("d.`shift` = %s", shift), ("p.product = %s", product), ("e.equipment = %s", equipment)):
        if val: where.append(cond); args.append(val)
    r = query(f"""select coalesce(sum(k.wafers),0) wafers, coalesce(sum(k.units_in),0) units_in, coalesce(sum(k.good_units),0) good_units,
                 coalesce(sum(k.first_pass_good_units),0) fp, coalesce(sum(k.scrap_units),0) scrap, coalesce(sum(k.cycle_minutes_total),0) cyc
          from kpi_production_summary k join dim_date d on d.date_key=k.date_key join dim_product p on p.product_key=k.product_key
          join dim_equipment e on e.equipment_key=k.equipment_key where {' and '.join(where)}""", args)[0]
    data = {"wafers": int(r["wafers"]), "units_in": int(r["units_in"]), "good_units": int(r["good_units"]),
            "final_yield_pct": ratio(r["good_units"], r["units_in"]), "first_pass_yield_pct": ratio(r["fp"], r["units_in"]),
            "scrap_rate_pct": ratio(r["scrap"], r["units_in"]), "avg_cycle_minutes": ratio(r["cyc"], r["wafers"], 1, 1)}
    return ok(data, params={"from": d1, "to": d2, "shift": shift, "product": product, "equipment": equipment})

@app.get("/api/v1/kpis/yield-by-equipment")
def yield_by_equipment():
    d1, d2 = p_range(); limit = p_int("limit", 10, 1, 50); order = p_choice("order", ["asc", "desc"]) or "asc"
    where, args = ["1=1"], []
    for cond, val in (("d.`date` >= %s", d1), ("d.`date` <= %s", d2)):
        if val: where.append(cond); args.append(val)
    rows = query(f"""select e.equipment, e.process_stage, e.fab_area, sum(k.wafers) wafers, sum(k.good_units) good_units, sum(k.units_in) units_in
          from kpi_production_summary k join dim_date d on d.date_key=k.date_key join dim_equipment e on e.equipment_key=k.equipment_key
          where {' and '.join(where)} group by e.equipment, e.process_stage, e.fab_area
          order by sum(k.good_units)/sum(k.units_in) {order} limit %s""", args + [limit])
    data = [{"equipment": r["equipment"], "process_stage": r["process_stage"], "fab_area": r["fab_area"], "wafers": int(r["wafers"]),
             "final_yield_pct": ratio(r["good_units"], r["units_in"])} for r in rows]
    return ok(data, count=len(data), params={"from": d1, "to": d2, "limit": limit, "order": order})

@app.get("/api/v1/kpis/equipment/<equipment>/oee")
def equipment_oee(equipment):
    d1, d2 = p_range(); exists("dim_equipment", "equipment", equipment, "equipment")
    where, args = ["e.equipment = %s"], [equipment]
    for cond, val in (("k.`date` >= %s", d1), ("k.`date` <= %s", d2)):
        if val: where.append(cond); args.append(val)
    r = query(f"""select sum(k.available_minutes) av, sum(k.run_minutes) run, sum(k.unplanned_downtime_minutes) ud, sum(k.planned_downtime_minutes) pd, sum(k.failures) f,
                 sum(k.units_in) u, sum(k.good_units) g, sum(k.cycle_minutes_total) cyc, sum(k.benchmark_cycle_total) bench
          from kpi_equipment_daily k join dim_equipment e on e.equipment_key=k.equipment_key where {' and '.join(where)}""", args)[0]
    avail = float(r["run"]) / float(r["av"]) if r["av"] else None
    perf = min(1.0, float(r["bench"]) / float(r["cyc"])) if r["cyc"] else None
    qual = float(r["g"]) / float(r["u"]) if r["u"] else None
    oee = avail * perf * qual if None not in (avail, perf, qual) else None
    f = int(r["f"] or 0)
    data = {"equipment": equipment, "availability_pct": round(avail * 100, 2) if avail is not None else None, "performance_pct": round(perf * 100, 2) if perf is not None else None,
            "quality_pct": round(qual * 100, 2) if qual is not None else None, "oee_pct": round(oee * 100, 2) if oee is not None else None,
            "unplanned_failures": f, "unplanned_downtime_hours": round(float(r["ud"] or 0) / 60, 1),
            "mtbf_hours": round(float(r["run"]) / 60 / f, 1) if f else None, "mttr_hours": round(float(r["ud"]) / 60 / f, 2) if f else None}
    return ok(data, params={"from": d1, "to": d2})

@app.get("/api/v1/lots/at-risk")
def lots_at_risk():
    priority = p_choice("priority", ["High", "Medium", "Low", "Unassigned"]); limit = p_int("limit", 20, 1, 100)
    where, args = ["l.at_risk = 1"], []
    if priority: where.append("l.priority = %s"); args.append(priority)
    rows = query(f"""select l.lot_id, l.order_id, l.customer, l.priority, p.product, e.equipment, l.due_date, l.target_qty_prorated, l.actual_good_units, l.shortfall_units, l.slack_days, l.is_partial_lot
          from kpi_lot_delivery l join dim_product p on p.product_key=l.product_key join dim_equipment e on e.equipment_key=l.equipment_key
          where {' and '.join(where)} order by l.shortfall_units / l.target_qty_prorated desc, l.lot_id limit %s""", args + [limit])
    total = query(f"select count(*) n from kpi_lot_delivery l where {' and '.join(where)}", args)[0]["n"]
    for r in rows: r["shortfall_pct"] = ratio(r["shortfall_units"], r["target_qty_prorated"], 100, 1)
    return ok(rows, count=len(rows), total_matching=int(total), params={"priority": priority, "limit": limit},
              definition="at_risk = finished under its pro-rated production target with zero days of buffer before the due date")

@app.get("/api/v1/pipeline/status")
def pipeline_status():
    flow = query("select source_table, staging_rows, rejected_rows, clean_rows from dq_row_flow order by source_table")
    rej = query("select source_table, rule_name, `rows` from dq_rejected_summary order by source_table, `rows` desc")
    thru = query("select max(completion_timestamp) latest_completion, count(*) wafers from fact_wafer_production")[0]
    return ok({"data_through": thru["latest_completion"], "clean_wafers": int(thru["wafers"]), "sources": flow, "rejected_by_rule": rej},
              note="Rows rejected or held back by the dbt validation rules; nothing is deleted silently")

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "5000")), debug=False)
