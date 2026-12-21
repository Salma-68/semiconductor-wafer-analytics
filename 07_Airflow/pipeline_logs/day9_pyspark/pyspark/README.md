# Day 9 - PySpark sensor job

`spark_sensor_hourly.py` processes the high-volume sensor log with PySpark:

1. parses 65,485 raw log lines, converts Fahrenheit to Celsius, flags missing pressure and out-of-range readings, removes 325 duplicates
2. computes control limits per tool (mean + 3 standard deviations, faulty readings excluded) and flags control-limit breaches
3. aggregates hourly statistics (min, max, average, z-scores, anomaly flags)
4. checks whether each unplanned failure was preceded by an alert in the previous 24 hours
5. writes Parquet partitioned by `date` and `equipment` (the "processed zone" that goes to S3 on Day 12)

## One-time setup (Windows, PowerShell)
```
winget install EclipseAdoptium.Temurin.17.JDK      # Java; then CLOSE and reopen the terminal
java -version                                      # must print a version
pip install pyspark==3.5.3 pandas pyarrow
```
If `winget` is not available, install "Temurin 17 JDK" from adoptium.net instead.

## Run (from your project folder)
```
python pyspark\spark_sensor_hourly.py --input "raw_sources_full\raw_sources_full\sensor_logs.log" --events "raw_sources_full\raw_sources_full\maintenance_api_response.json" --out processed
```
Takes about 1 to 2 minutes. Expect warnings about `winutils.exe` / Hadoop on Windows: they are harmless because on Windows the job
writes the (small) results with pandas + pyarrow instead of Spark's own writer. All processing is still done by Spark.
On Linux or Mac, Spark writes the Parquet itself (`--writer spark`).

## Output (folder `processed`)
- `sensor_clean/date=YYYY-MM-DD/equipment=<tool>/*.parquet` - cleaned readings with flags and z-scores (65,160 rows)
- `sensor_hourly/date=.../equipment=.../*.parquet` - hourly statistics and anomaly flags (65,160 rows)
- `failure_alert_evaluation.csv` - one row per unplanned failure: first alert, lead time in hours
- `run_summary.json` - counts and the detection results
- `sample_outputs/` - small CSV samples for evidence

## Result on the full data (see sample_outputs/run_summary.json)
- 411 of 432 unplanned failures (95.1%) had a control-limit alert in the previous 24 hours; median lead time 9.6 hours
- 1,741 control-limit breaches in total; 99.8% of them were followed by a failure within 24 hours

## Notes and limits (say these in your report)
- Readings arrive every 2 hours, so each "hourly" bucket holds at most one reading. The hourly layout is what the brief asks for and is ready for denser data.
- The control limits are calculated on the same data they are evaluated on (no separate training period), so the detection figures are optimistic.
- Partitioning by date and tool creates 5,430 small files for this small dataset. A monthly partition would be better at this size; the brief's date + equipment layout is kept, and the job writes one file per partition.
