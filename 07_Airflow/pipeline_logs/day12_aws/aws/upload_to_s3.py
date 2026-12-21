"""Day 12: uploads the raw files and the processed (PySpark) output to the S3 zones.

Layout  : raw/<source>/ingestion_date=YYYY-MM-DD/<file>          (original files, never changed)
          processed/<dataset>/date=YYYY-MM-DD/equipment=<tool>/part-*.parquet
          processed/reports/<file>                                (run_summary.json, failure_alert_evaluation.csv)
Setup   : pip install boto3 ; aws configure
Run     : python upload_to_s3.py --bucket <name> --raw-dir "<raw_sources_full folder>" --processed-dir "<processed folder>" --dry-run
          python upload_to_s3.py --bucket <name> --raw-dir ... --processed-dir ...            (add --processed-limit 300 for a quick test)
"""
import argparse, mimetypes
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

SOURCES = {"production_system_export.csv": "production_system", "defect_inspection.xlsx": "defect_inspection", "sensor_logs.log": "sensor_logs",
           "maintenance_api_response.json": "maintenance_api", "master_data.xlsx": "master_data", "orders_targets.xlsx": "orders_targets"}

def plan(raw_dir, processed_dir, limit, today):
    items = []
    for fname, src in SOURCES.items():
        p = Path(raw_dir) / fname
        if p.is_file(): items.append((p, f"raw/{src}/ingestion_date={today}/{fname}"))
    pd_ = Path(processed_dir)
    if pd_.is_dir():
        files = sorted(f for f in pd_.rglob("*") if f.is_file() and f.suffix in (".parquet",) )
        for f in (files[:limit] if limit else files): items.append((f, "processed/" + f.relative_to(pd_).as_posix()))
        for r in ("run_summary.json", "failure_alert_evaluation.csv"):
            if (pd_ / r).is_file(): items.append((pd_ / r, f"processed/reports/{r}"))
    return items

def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--bucket", required=True); ap.add_argument("--raw-dir", required=True); ap.add_argument("--processed-dir", required=True)
    ap.add_argument("--region", default="ap-south-1"); ap.add_argument("--dry-run", action="store_true"); ap.add_argument("--processed-limit", type=int, default=0)
    ap.add_argument("--threads", type=int, default=16); a = ap.parse_args(argv)
    items = plan(a.raw_dir, a.processed_dir, a.processed_limit, date.today().isoformat())
    raw = [i for i in items if i[1].startswith("raw/")]; proc = [i for i in items if i[1].startswith("processed/")]
    mb = sum(p.stat().st_size for p, _ in items) / 1e6
    print(f"{'DRY RUN - nothing uploaded. ' if a.dry_run else ''}{len(raw)} raw files and {len(proc)} processed files ({mb:.1f} MB) -> s3://{a.bucket}/")
    for p, k in items[:8] + ([] if len(items) <= 8 else [(None, "...")]) + items[-2:]: print("  ", k)
    if a.dry_run: return 0
    import boto3
    s3 = boto3.client("s3", region_name=a.region)
    def put(it):
        p, k = it; s3.upload_file(str(p), a.bucket, k, ExtraArgs={"ServerSideEncryption": "AES256", "ContentType": mimetypes.guess_type(p.name)[0] or "application/octet-stream"})
    with ThreadPoolExecutor(a.threads) as ex: list(ex.map(put, items))
    print(f"Uploaded {len(items)} files."); return 0

if __name__ == "__main__":
    raise SystemExit(main())
