# Builds a clean, numbered submission folder by COPYING files from your project folder.
# It never moves or deletes anything in your original folder. Run it in PowerShell:
#   powershell -ExecutionPolicy Bypass -File arrange_submission.ps1
# Edit the two paths below only if your folders are somewhere else.
$src = "C:\Users\salma\Downloads\SEMICONDUCTOR PROJECT"
$dst = "C:\Users\salma\Downloads\WAFER_SUBMISSION"

$sections = "00_README","01_Charter_and_Inventory","02_Diagrams","03_SQL","04_Python_Cleaning_EDA","05_dbt","06_PySpark","07_Airflow","08_API_Postman","09_AWS","10_PowerBI","11_Final_Report_and_Slides","12_Data"
foreach ($s in $sections) { New-Item -ItemType Directory -Force -Path (Join-Path $dst $s) | Out-Null }

function Find-File($name) {
    Get-ChildItem -Path $src -Recurse -File -Filter $name -ErrorAction SilentlyContinue |
        Where-Object { $_.FullName -notlike "$dst*" -and $_.FullName -notlike "*\processed\*" } |
        Sort-Object LastWriteTime -Descending | Select-Object -First 1
}
function Copy-File($name, $to) {
    $f = Find-File $name
    if ($f) { Copy-Item $f.FullName (Join-Path $dst $to) -Force; Write-Host ("OK         {0,-45} -> {1}" -f $name, $to) -ForegroundColor Green }
    else    { Write-Host ("NOT FOUND  {0}" -f $name) -ForegroundColor Yellow }
}
# copies the whole folder that contains a marker file (handles the doubled folder names)
function Copy-DirOf($marker, $to, $excludes) {
    $f = Find-File $marker
    if (-not $f) { Write-Host ("NOT FOUND  folder with {0}" -f $marker) -ForegroundColor Yellow; return }
    $target = Join-Path $dst $to
    robocopy $f.DirectoryName $target /E /XD $excludes /NFL /NDL /NJH /NJS /NP | Out-Null
    Write-Host ("OK         folder of {0,-30} -> {1}" -f $marker, $to) -ForegroundColor Green
}

# 01 charter and inventory
Copy-File "Day1_Project_Charter_and_KPI_Register.xlsx" "01_Charter_and_Inventory"
Copy-File "Day2_Data_Inventory_and_Dictionary.xlsx"   "01_Charter_and_Inventory"
# 02 diagrams
foreach ($n in "1_architecture.drawio","1_architecture.png","1_architecture.pdf","2_erd.drawio","2_erd.png","2_erd.pdf","3_lineage.drawio","3_lineage.png","3_lineage.pdf","dbt_lineage.png") { Copy-File $n "02_Diagrams" }
# 03 SQL
foreach ($n in "schema_v2.sql","04_setup_schemas_users.sql","05_staging_tables.sql","05_profiling_queries.sql","06_dbt_schemas.sql","kpis_part1.sql") { Copy-File $n "03_SQL" }
Copy-File "Day4_5_Database_and_Profiling_Report.xlsx" "03_SQL"
# 04 python, cleaning, EDA
foreach ($n in "load_staging.py","load_data_v2.py","clean_data.py","eda.py","Day6_Cleaning_and_EDA_Report.xlsx") { Copy-File $n "04_Python_Cleaning_EDA" }
Copy-DirOf "cleaning_log.csv" "04_Python_Cleaning_EDA\clean_data_output" @()
Copy-DirOf "01_yield_by_product.png" "04_Python_Cleaning_EDA\eda_charts" @()
# 05 dbt (project without its generated target and logs folders)
Copy-DirOf "dbt_project.yml" "05_dbt\wafer_dbt" @("target","logs","dbt_packages","__pycache__")
Copy-File "Day7_8_dbt_Report.xlsx" "05_dbt"
# 06 PySpark: script and small samples only (the full processed folder has about 11,000 files)
Copy-File "spark_sensor_hourly.py" "06_PySpark"
$proc = Get-ChildItem -Path $src -Recurse -Directory -Filter "processed" -ErrorAction SilentlyContinue | Where-Object { $_.FullName -notlike "$dst*" } | Select-Object -First 1
if ($proc) {
    foreach ($n in "run_summary.json","failure_alert_evaluation.csv") { if (Test-Path (Join-Path $proc.FullName $n)) { Copy-Item (Join-Path $proc.FullName $n) (Join-Path $dst "06_PySpark") -Force; Write-Host "OK         $n -> 06_PySpark" -ForegroundColor Green } }
    $sample = Join-Path $proc.FullName "sensor_hourly\date=2026-01-01"
    if (Test-Path $sample) { robocopy $sample (Join-Path $dst "06_PySpark\parquet_example\sensor_hourly\date=2026-01-01") /E /NFL /NDL /NJH /NJS /NP | Out-Null; Write-Host "OK         one example date of Parquet output -> 06_PySpark" -ForegroundColor Green }
} else { Write-Host "NOT FOUND  processed folder (run the Spark job)" -ForegroundColor Yellow }
# 07 Airflow and orchestration
foreach ($n in "wafer_pipeline_daily.py","run_pipeline.py","pipeline_config.json","airflow_wsl_setup.sh") { Copy-File $n "07_Airflow" }
Copy-DirOf "1_full_pipeline_run.log" "07_Airflow\evidence" @()
Copy-DirOf "alerts.log" "07_Airflow\pipeline_logs" @()
# 08 API and Postman
foreach ($n in "app.py","Wafer_KPI_API.postman_collection.json","Wafer_API_local.postman_environment.json","newman_run.txt") { Copy-File $n "08_API_Postman" }
# 09 AWS
foreach ($n in "setup_s3.py","upload_to_s3.py","deployment_record.md","cloud_architecture.png") { Copy-File $n "09_AWS" }
Copy-DirOf "etl_writer_policy.json" "09_AWS\iam" @()
# 10 Power BI
foreach ($n in "measures.dax","control_values.txt","PowerBI_Build_Guide.md","wafer_theme.json") { Copy-File $n "10_PowerBI" }
Get-ChildItem -Path $src -Recurse -File -Include *.pbix -ErrorAction SilentlyContinue | Where-Object { $_.FullName -notlike "$dst*" } | ForEach-Object { Copy-Item $_.FullName (Join-Path $dst "10_PowerBI") -Force; Write-Host ("OK         {0} -> 10_PowerBI" -f $_.Name) -ForegroundColor Green }
# 12 data (raw files only; the generated star-schema CSVs are optional)
Copy-DirOf "production_system_export.csv" "12_Data\raw_sources_full" @()

# --- remove real passwords from the COPIED python files (your originals are untouched) ---
Get-ChildItem -Path $dst -Recurse -File -Include *.py | ForEach-Object {
    $text = Get-Content $_.FullName -Raw
    $clean = [regex]::Replace($text, '(?m)^(\s*(?:DB_)?PASSWORD\s*=\s*)"(?!your_password)[^"]*"', '$1"your_password"')
    if ($clean -ne $text) { Set-Content -Path $_.FullName -Value $clean -NoNewline; Write-Host ("SCRUBBED   password removed from {0}" -f $_.Name) -ForegroundColor Cyan }
}

# --- README index ---
$readme = @"
# Semiconductor Wafer Yield and Equipment Analytics - submission

Intern: Salma Beevi | Career Solutions | 15-day project

| Folder | Brief deliverable | Evidence in this folder |
|---|---|---|
| 01_Charter_and_Inventory | 1 Project charter, scope, KPI definitions, source inventory | Excel workbooks |
| 02_Diagrams | 2 Architecture, ERD, lineage | .drawio and exported PNG/PDF |
| 03_SQL | 3 DDL, DML, views, indexes, analytical queries | .sql files and the profiling report |
| 04_Python_Cleaning_EDA | 4 Python/pandas cleaning and EDA | .py scripts, clean data output, charts |
| 05_dbt | 5 dbt project with sources, models, tests, documentation | wafer_dbt project and evidence logs |
| 06_PySpark | 6 PySpark job and partitioned outputs | script, run summary, example Parquet partition |
| 07_Airflow | 7 Airflow DAG with execution evidence and error handling | DAG, orchestrator, logs, screenshots |
| 08_API_Postman | 8 Postman collection and test results | API code, collection, run report |
| 09_AWS | 9 AWS deployment notes, S3 structure, IAM design | scripts, policies, deployment record |
| 10_PowerBI | 10 Power BI report, semantic model, DAX | .pbix, measures.dax, dashboard export |
| 11_Final_Report_and_Slides | 11 Final report, findings, recommendations, presentation | PDF report and slides |
| 12_Data | Input data | raw source files |

Run order: schema and staging load -> profiling -> cleaning and EDA -> dbt -> PySpark -> pipeline (Airflow or run_pipeline.py) -> Power BI refresh.
Passwords and keys are not included: set DB_PASSWORD and DBT_PASSWORD as environment variables.
"@
Set-Content -Path (Join-Path $dst "00_README\README.md") -Value $readme

$mb = [math]::Round(((Get-ChildItem $dst -Recurse -File | Measure-Object Length -Sum).Sum / 1MB), 1)
Write-Host ""
Write-Host "Done. $mb MB in $dst" -ForegroundColor Green
Write-Host "Next: put your screenshots and the final report/slides (PDF) in the numbered folders, then zip the folder."
