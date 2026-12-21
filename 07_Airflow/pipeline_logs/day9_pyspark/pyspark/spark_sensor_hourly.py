"""Day 9: PySpark job for the high-volume sensor data.

Reads   : raw sensor log (text) and the maintenance API response (JSON)   -> the S3 'raw zone' in the cloud version
Does    : parse -> clean (Fahrenheit to Celsius, flags, duplicates) -> control limits per tool -> hourly statistics -> anomaly flags
          -> check how many unplanned failures were preceded by an anomaly alert
Writes  : Parquet partitioned by date and equipment (the 'processed zone'), plus small CSV samples and run_summary.json

Setup   : pip install pyspark==3.5.3 pandas pyarrow      (Java 8, 11 or 17 must be installed: java -version)
Run     : python spark_sensor_hourly.py --input "<raw_sources_full>/sensor_logs.log" --events "<raw_sources_full>/maintenance_api_response.json" --out processed
"""
import argparse, json, os, shutil, sys, time
from pathlib import Path
from pyspark.sql import SparkSession, functions as F

ap = argparse.ArgumentParser()
ap.add_argument("--input", required=True, help="raw sensor_logs.log")
ap.add_argument("--events", required=True, help="maintenance_api_response.json")
ap.add_argument("--out", default="processed", help="output folder (processed zone)")
ap.add_argument("--writer", default="auto", choices=["auto", "spark", "pandas"],
                help="auto = Spark's own writer on Linux/Mac, pandas+pyarrow on Windows (Spark's writer needs winutils.exe there)")
ap.add_argument("--z", type=float, default=3.0, help="control limit in standard deviations")
ap.add_argument("--lookback-hours", type=int, default=24, help="alert window before a failure")
args = ap.parse_args()

os.environ.setdefault("PYSPARK_PYTHON", sys.executable)
os.environ.setdefault("PYSPARK_DRIVER_PYTHON", sys.executable)
writer = ("pandas" if sys.platform.startswith("win") else "spark") if args.writer == "auto" else args.writer
# plain forward-slash paths: Spark mishandles the %20 that as_uri() creates for spaces (e.g. 'SEMICONDUCTOR PROJECT')
uri = lambda p: Path(p).resolve().as_posix()
T0 = time.time()
def step(msg): print(f"[{time.time() - T0:5.1f}s] {msg}", flush=True)

spark = (SparkSession.builder.appName("wafer_sensor_hourly").master("local[*]")
         .config("spark.sql.shuffle.partitions", "8").config("spark.sql.session.timeZone", "UTC")
         .config("spark.driver.bindAddress", "127.0.0.1").config("spark.driver.host", "127.0.0.1")
         .config("spark.ui.enabled", "false").config("spark.ui.showConsoleProgress", "false").getOrCreate())
spark.sparkContext.setLogLevel("ERROR")

# ---------------- 1. parse the raw log lines ----------------
raw = spark.read.text(uri(args.input)).withColumnRenamed("value", "raw_line").filter(F.length("raw_line") > 0)
num = lambda pattern: F.nullif(F.regexp_extract("raw_line", pattern, 1), F.lit("")).cast("double")   # 'NA' does not match, so it becomes NULL
parsed = raw.select(
    F.to_timestamp(F.regexp_replace(F.split("raw_line", r"\|").getItem(0), "Z$", ""), "yyyy-MM-dd'T'HH:mm:ss").alias("reading_timestamp"),
    F.regexp_extract("raw_line", r"TOOL=([^|]+)", 1).alias("equipment"),
    num(r"TEMP_C=(-?[0-9.]+)").alias("temp_c"), num(r"TEMP_F=(-?[0-9.]+)").alias("temp_f"),
    num(r"PRESS_KPA=(-?[0-9.]+)").alias("pressure"), num(r"VIB_MMS=(-?[0-9.]+)").alias("vibration"))
n_raw = parsed.count(); step(f"1. parsed {n_raw:,} log lines")

# ---------------- 2. clean ----------------
clean = (parsed.dropDuplicates(["equipment", "reading_timestamp"])
    .withColumn("temp_converted_from_f", (F.col("temp_c").isNull() & F.col("temp_f").isNotNull()).cast("int"))
    .withColumn("temperature", F.coalesce(F.col("temp_c"), F.round((F.col("temp_f") - 32) * 5 / 9, 2)))
    .withColumn("is_missing_pressure", F.col("pressure").isNull().cast("int"))
    .withColumn("is_out_of_range", ((F.col("temperature") < -50) | (F.col("temperature") > 200) | (F.col("pressure") < 50)
                                    | (F.col("pressure") > 150) | (F.col("vibration") < 0) | (F.col("vibration") > 10)).cast("int"))
    .drop("temp_c", "temp_f")
    .withColumn("date", F.to_date("reading_timestamp")).withColumn("hour", F.date_trunc("hour", F.col("reading_timestamp"))))
n_clean = clean.count(); step(f"2. cleaned: {n_clean:,} readings after removing {n_raw - n_clean:,} duplicates")

# ---------------- 3. control limits per tool (readings flagged as faulty are excluded) ----------------
limits = (clean.filter("is_out_of_range = 0").groupBy("equipment")
    .agg(F.avg("temperature").alias("temp_mean"), F.stddev("temperature").alias("temp_sd"),
         F.avg("vibration").alias("vib_mean"), F.stddev("vibration").alias("vib_sd")))
scored = (clean.join(limits, "equipment")
    .withColumn("temp_z", F.round((F.col("temperature") - F.col("temp_mean")) / F.col("temp_sd"), 2))
    .withColumn("vib_z", F.round((F.col("vibration") - F.col("vib_mean")) / F.col("vib_sd"), 2))
    .withColumn("is_control_limit_breach", (((F.col("temp_z") > args.z) | (F.col("vib_z") > args.z)) & (F.col("is_out_of_range") == 0)).cast("int"))
    .withColumn("anomaly_type", F.when(F.col("is_out_of_range") == 1, "sensor_fault")
                 .when(F.col("is_control_limit_breach") == 1, "control_limit").otherwise(F.lit(None)))
    .drop("temp_mean", "temp_sd", "vib_mean", "vib_sd").cache())

step("3. control limits and anomaly scoring defined")
# ---------------- 4. hourly statistics ----------------
hourly = (scored.groupBy("date", "equipment", "hour")
    .agg(F.count("*").alias("readings"),
         F.round(F.avg("temperature"), 2).alias("temp_avg"), F.round(F.min("temperature"), 2).alias("temp_min"), F.round(F.max("temperature"), 2).alias("temp_max"),
         F.round(F.avg("pressure"), 2).alias("pressure_avg"), F.round(F.avg("vibration"), 3).alias("vib_avg"), F.round(F.max("vibration"), 3).alias("vib_max"),
         F.max("temp_z").alias("temp_z_max"), F.max("vib_z").alias("vib_z_max"),
         F.max("is_control_limit_breach").alias("has_control_limit_breach"), F.max("is_out_of_range").alias("has_sensor_fault"),
         F.sum("is_missing_pressure").alias("missing_pressure_readings")))

# ---------------- 5. did the alerts come before the failures? ----------------
ev = (spark.read.option("multiLine", True).json(uri(args.events)).select(F.explode("events").alias("e")).select("e.*")
      .filter(F.col("type") == "Unplanned Failure")
      .select(F.col("event_id"), F.col("tool").alias("equipment"), F.col("failure_type"),
              F.to_timestamp(F.regexp_replace("start_time", "Z$", ""), "yyyy-MM-dd'T'HH:mm:ss").alias("failure_start")))
alerts = scored.filter("is_control_limit_breach = 1").select("equipment", F.col("reading_timestamp").alias("alert_time"))
lb = args.lookback_hours
hits = (ev.join(alerts, (ev.equipment == alerts.equipment) & (alerts.alert_time < ev.failure_start)
                & (alerts.alert_time >= ev.failure_start - F.expr(f"INTERVAL {lb} HOURS")), "left")
        .groupBy("event_id", ev.equipment, "failure_type", "failure_start")
        .agg(F.min("alert_time").alias("first_alert"), F.count("alert_time").alias("alerts_in_window"))
        .withColumn("detected", (F.col("first_alert").isNotNull()).cast("int"))
        .withColumn("lead_hours", F.round((F.unix_timestamp("failure_start") - F.unix_timestamp("first_alert")) / 3600, 1)))
n_fail = hits.count(); n_det = hits.filter("detected = 1").count()
lead = hits.filter("detected = 1").agg(F.percentile_approx("lead_hours", 0.5).alias("median"), F.min("lead_hours").alias("min"), F.max("lead_hours").alias("max")).first()
n_alerts = alerts.count(); step(f"5. failure/alert evaluation: {n_det} of {n_fail} failures had an alert in the previous {lb} h")
good_alerts = (alerts.join(ev, (alerts.equipment == ev.equipment) & (alerts.alert_time < ev.failure_start)
               & (alerts.alert_time >= ev.failure_start - F.expr(f"INTERVAL {lb} HOURS")), "inner").select(alerts.equipment, "alert_time").distinct().count())

# ---------------- 6. write the processed zone ----------------
out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
def write(df, name, parts):
    path = out / name
    if path.exists(): shutil.rmtree(path)
    if writer == "spark":
        # one file per date/equipment partition (avoids thousands of tiny files per task)
        df.repartition(*parts).write.mode("overwrite").partitionBy(*parts).parquet(path.resolve().as_posix())
    else:
        pdf = df.toPandas()
        for c in parts: pdf[c] = pdf[c].astype(str)
        pdf = pdf.sort_values(parts)        # contiguous rows per partition -> one file per partition
        pdf.to_parquet(path, engine="pyarrow", partition_cols=parts, index=False, max_partitions=20000)
    return path
step(f"6. writing Parquet with the {writer} writer")
write(scored.drop("hour"), "sensor_clean", ["date", "equipment"])
write(hourly, "sensor_hourly", ["date", "equipment"])
hits_pd = hits.orderBy("failure_start").toPandas(); hits_pd.to_csv(out / "failure_alert_evaluation.csv", index=False)
sample = out / "sample_outputs"; sample.mkdir(exist_ok=True)
hourly.orderBy(F.desc("temp_z_max")).limit(200).toPandas().to_csv(sample / "hourly_top_anomalies_sample.csv", index=False)
scored.filter("anomaly_type is not null").orderBy("reading_timestamp").limit(500).toPandas().to_csv(sample / "anomaly_readings_sample.csv", index=False)

summary = {"writer": writer, "raw_lines": n_raw, "clean_readings": n_clean, "duplicates_removed": n_raw - n_clean,
           "sensor_faults": scored.filter("is_out_of_range = 1").count(), "missing_pressure": scored.filter("is_missing_pressure = 1").count(),
           "converted_from_fahrenheit": scored.filter("temp_converted_from_f = 1").count(), "hourly_rows": hourly.count(),
           "control_limit_breaches": n_alerts, "unplanned_failures": n_fail, "failures_with_prior_alert": n_det,
           "detection_rate_pct": round(n_det / n_fail * 100, 1) if n_fail else None,
           "median_lead_hours": lead["median"], "min_lead_hours": lead["min"], "max_lead_hours": lead["max"],
           "alerts_followed_by_failure_within_window": good_alerts, "alert_precision_pct": round(good_alerts / n_alerts * 100, 1) if n_alerts else None,
           "lookback_hours": lb, "control_limit_z": args.z}
json.dump(summary, open(out / "run_summary.json", "w"), indent=2)
print(json.dumps(summary, indent=2)); print("Output written to", out.resolve())
spark.stop()