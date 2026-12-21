"""Day 10: pipeline orchestrator - the same task graph as dags/wafer_pipeline_daily.py, runnable on Windows without Airflow.

Task graph (arrows = depends on):
  check_raw_files -> load_staging -> spark_sensor_hourly ----------------------------+-> export_powerbi_data
                                  \\-> dbt_source_freshness -> dbt_run -> dbt_test ----/

Features : dependencies, tasks in parallel where possible, retries with delay, alert + skipped downstream tasks on failure,
           audit rows in wafer_audit.audit_pipeline_run, dbt test results in audit_dq_result, a log file per run.
           Reruns are safe (idempotent): staging is truncated and reloaded, dbt rebuilds its tables, Spark overwrites its output.
Run      : set DB_PASSWORD (and DBT_PASSWORD), then   python run_pipeline.py --config pipeline_config.json
Options  : --dry-run | --only dbt_run | --simulate-failure dbt_test [--always]
"""
import argparse, json, os, re, shutil, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
import pymysql

ap = argparse.ArgumentParser()
ap.add_argument("--config", default="pipeline_config.json")
ap.add_argument("--dry-run", action="store_true", help="print the plan and stop")
ap.add_argument("--only", help="run one task (and nothing else)")
ap.add_argument("--simulate-failure", help="make this task fail on its first attempt (shows retries); add --always to make it fail every time (shows alert + skipped tasks)")
ap.add_argument("--always", action="store_true")
args = ap.parse_args()
HERE = Path(__file__).resolve().parent
cfg = json.load(open(args.config))
P = cfg["paths"]
P.setdefault("load_staging", str(HERE / "scripts" / "load_staging.py")); P.setdefault("export_script", str(HERE / "scripts" / "export_for_powerbi.py"))
RETRIES = cfg.get("retries", 2); DELAY = cfg.get("retry_delay_seconds", 10)
DAG_ID = "wafer_pipeline_daily"
LOG_DIR = Path(cfg.get("log_dir", HERE / "pipeline_logs")); LOG_DIR.mkdir(parents=True, exist_ok=True)
STAMP = datetime.now().strftime("%Y%m%d_%H%M%S"); LOG = LOG_DIR / f"run_{STAMP}.log"
lock = threading.Lock()

def log(msg):
    line = f"{datetime.now():%H:%M:%S}  {msg}"
    with lock:
        print(line, flush=True)
        with open(LOG, "a", encoding="utf-8") as f: f.write(line + "\n")

# ---------------- environment for the child processes ----------------
ENV = os.environ.copy()
ENV.update({"RAW_DIR": P["raw_dir"], "PROCESSED_DIR": P["processed_dir"], "POWERBI_DIR": P["powerbi_dir"], "DBT_PROFILES_DIR": P["dbt_project"],
            "DB_USER": os.environ.get("DB_USER", "root"), "DB_PASSWORD": os.environ.get("DB_PASSWORD", "")})
ENV.setdefault("DBT_PASSWORD", ENV["DB_PASSWORD"]); ENV.setdefault("DBT_USER", ENV["DB_USER"])
ENV["DBT_USE_COLORS"] = "false"; ENV["NO_COLOR"] = "1"
ANSI = re.compile(r"\x1b\[[0-9;]*m")
PY = sys.executable; DBT = shutil.which("dbt") or "dbt"

def check_raw_files():
    need = ["production_system_export.csv", "defect_inspection.xlsx", "sensor_logs.log", "maintenance_api_response.json", "master_data.xlsx", "orders_targets.xlsx"]
    missing = [f for f in need if not (Path(P["raw_dir"]) / f).is_file() or (Path(P["raw_dir"]) / f).stat().st_size == 0]
    if missing: raise RuntimeError("Missing or empty raw files: " + ", ".join(missing))
    return f"all {len(need)} raw files present"

TASKS = {   # name: (command list or python callable, working directory, depends on)
    "check_raw_files":      (check_raw_files, None, []),
    "load_staging":         ([PY, P["load_staging"]], None, ["check_raw_files"]),
    "spark_sensor_hourly":  ([PY, P["spark_job"], "--input", str(Path(P["raw_dir"]) / "sensor_logs.log"), "--events", str(Path(P["raw_dir"]) / "maintenance_api_response.json"), "--out", P["processed_dir"]], None, ["load_staging"]),
    "dbt_source_freshness": ([DBT, "source", "freshness", "--profiles-dir", P["dbt_project"]], P["dbt_project"], ["load_staging"]),
    "dbt_run":              ([DBT, "run", "--profiles-dir", P["dbt_project"]], P["dbt_project"], ["dbt_source_freshness"]),
    "dbt_test":             ([DBT, "test", "--profiles-dir", P["dbt_project"]], P["dbt_project"], ["dbt_run"]),
    "export_powerbi_data":  ([PY, P["export_script"], P["powerbi_dir"]], None, ["dbt_test", "spark_sensor_hourly"]),
}

# ---------------- audit ----------------
def db():
    return pymysql.connect(host=ENV.get("DB_HOST", "localhost"), user=ENV["DB_USER"], password=ENV["DB_PASSWORD"], database="wafer_audit", autocommit=True)

def audit(task, started, status, detail="", rows_loaded=None, error=None):
    try:
        with db() as c, c.cursor() as cur:
            cur.execute("insert into audit_pipeline_run (dag_id, task_id, source_name, started_at, finished_at, status, rows_loaded, error_message) values (%s,%s,%s,%s,%s,%s,%s,%s)",
                        (DAG_ID, task, detail[:40], started, datetime.now(), status, rows_loaded, (error or "")[:2000] or None))
            return cur.lastrowid
    except Exception as e:
        log(f"   (audit not written: {type(e).__name__}: {str(e)[:80]})"); return None

def store_dbt_tests(run_id):
    """Copy every dbt test result into wafer_audit.audit_dq_result (feeds the Data Quality Monitor page)."""
    rr = Path(P["dbt_project"]) / "target" / "run_results.json"
    if not rr.exists() or run_id is None: return 0
    rows = []
    for r in json.load(open(rr))["results"]:
        if not r["unique_id"].startswith("test."): continue
        st = {"pass": "PASS", "warn": "WARN", "fail": "FAIL", "error": "FAIL"}.get(r["status"], r["status"].upper())
        rows.append((run_id, r["unique_id"].split(".")[2][:80], "", st, int(r.get("failures") or 0)))
    with db() as c, c.cursor() as cur:
        cur.executemany("insert into audit_dq_result (run_id, test_name, table_name, status, failed_rows) values (%s,%s,%s,%s,%s)", rows)
    return len(rows)

# ---------------- running one task ----------------
def run_task(name):
    cmd, cwd, _ = TASKS[name]; started = datetime.now(); err = ""
    for attempt in range(1, RETRIES + 2):
        t0 = time.time()
        log(f"[{name}] attempt {attempt}/{RETRIES + 1} started")
        try:
            if args.simulate_failure == name and (args.always or attempt == 1):
                raise RuntimeError("simulated failure (--simulate-failure)")
            if callable(cmd): out = cmd(); tail = str(out)
            else:
                r = subprocess.run(cmd, cwd=cwd, env=ENV, capture_output=True, text=True, encoding="utf-8", errors="replace")
                out = ANSI.sub("", (r.stdout or "") + (r.stderr or "")); tail = "\n".join(out.strip().splitlines()[-6:])
                if r.returncode != 0: raise RuntimeError(f"exit code {r.returncode}: " + tail[-400:])
            detail, rows = "", None
            if name == "load_staging": rows = sum(int(x.replace(",", "")) for x in re.findall(r"loaded ([\d,]+) rows", out))
            if name in ("dbt_run", "dbt_test"):
                m = re.search(r"Done\. (PASS=\d+ WARN=\d+ ERROR=\d+(?: SKIP=\d+)?)", out); detail = m.group(1) if m else ""
            rid = audit(name, started, "SUCCESS", detail, rows)
            if name == "dbt_test": log(f"   {store_dbt_tests(rid)} dbt test results saved to audit_dq_result")
            log(f"[{name}] SUCCESS in {time.time() - t0:.1f}s  {detail}" + (f"  ({rows:,} rows loaded)" if rows else ""))
            for l in tail.splitlines()[-3:]: log(f"      {l}")
            return "success"
        except Exception as e:
            err = str(e); log(f"[{name}] FAILED attempt {attempt}: {err[:300]}")
            if attempt <= RETRIES: log(f"[{name}] retrying in {DELAY}s"); time.sleep(DELAY)
    audit(name, started, "FAILED", "", None, err)
    log(f"ALERT: task '{name}' failed after {RETRIES + 1} attempts. Downstream tasks will be skipped.")
    with open(LOG_DIR / "alerts.log", "a", encoding="utf-8") as f: f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S}  {DAG_ID}.{name} FAILED: {err[:300]}\n")
    return "failed"

# ---------------- scheduler: run every task whose dependencies are done ----------------
def main():
    plan = [args.only] if args.only else list(TASKS)
    bad = [f"{k} = {v}" for k, v in P.items() if k not in ("processed_dir", "powerbi_dir") and not Path(v).exists()]
    if bad:
        for b in bad: log(f"MISSING PATH in config: {b}")
        log("Fix pipeline_config.json (use forward slashes) and run again."); return 2
    log(f"Pipeline {DAG_ID} - {len(plan)} tasks - log file {LOG}")
    for t in plan: log(f"   {t:<22} depends on: {', '.join(d for d in TASKS[t][2] if d in plan) or '-'}")
    if args.dry_run: log("Dry run: nothing executed."); return 0
    status = {}; t_start = time.time(); started = datetime.now()
    with ThreadPoolExecutor(max_workers=3) as pool:
        running = {}
        while len(status) < len(plan):
            for t in plan:
                if t in status or t in running: continue
                deps = [d for d in TASKS[t][2] if d in plan]
                if any(status.get(d) in ("failed", "skipped") for d in deps):
                    status[t] = "skipped"; log(f"[{t}] SKIPPED because an upstream task failed"); audit(t, datetime.now(), "SKIPPED", "upstream failed")
                elif all(status.get(d) == "success" for d in deps): running[t] = pool.submit(run_task, t)
            for t, f in list(running.items()):
                if f.done(): status[t] = f.result(); del running[t]
            time.sleep(0.3)
    ok = all(v == "success" for v in status.values())
    log(f"Pipeline finished in {time.time() - t_start:.0f}s: " + ", ".join(f"{k}={v}" for k, v in status.items()))
    audit("PIPELINE", started, "SUCCESS" if ok else "FAILED", f"{sum(v == 'success' for v in status.values())}/{len(plan)} tasks ok")
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
