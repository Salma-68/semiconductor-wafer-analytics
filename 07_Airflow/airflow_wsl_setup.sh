#!/usr/bin/env bash
# Sets up Apache Airflow in WSL 2 (Ubuntu) for the wafer pipeline.  Run inside the Ubuntu terminal:   bash airflow_wsl_setup.sh
# Takes about 10 minutes. Re-running is safe. Use  --env-only  to skip the installs and only rewrite ~/airflow_env.sh.
set -e

# ---- EDIT ONLY THIS LINE if your project is somewhere else (Windows path C:\Users\salma\Downloads\SEMICONDUCTOR PROJECT) ----
WIN_PROJECT="/mnt/c/Users/salma/Downloads/SEMICONDUCTOR PROJECT"
# ---------------------------------------------------------------------------------------------------------------------------

if [ ! -d "$WIN_PROJECT" ]; then echo "ERROR: folder not found: $WIN_PROJECT"; echo "In Ubuntu, type:  ls /mnt/c/Users   to find your user name."; exit 1; fi
ln -sfn "$WIN_PROJECT" "$HOME/proj"          # a link without spaces: ~/proj

if [ "$1" != "--env-only" ]; then
  echo "== 1/5 system packages (asks for your Ubuntu password)"
  sudo apt-get update -y
  sudo apt-get install -y python3-venv python3-pip openjdk-17-jre-headless
  PYV="3.12"
  echo "== 2/5 Airflow environment (~/af, Python $PYV)"
  uv venv --seed --python 3.12 "$HOME/af"
  "$HOME/af/bin/pip" install --upgrade pip
  "$HOME/af/bin/pip" install "apache-airflow==2.10.5" pymysql \
      --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-2.10.5/constraints-${PYV}.txt"
  echo "== 3/5 tools environment (~/tools): pandas, pyspark, dbt"
  uv venv --seed --python 3.12 "$HOME/tools"
  "$HOME/tools/bin/pip" install --upgrade pip
  "$HOME/tools/bin/pip" install pandas openpyxl pyarrow pymysql cryptography "pyspark==3.5.3" dbt-mysql
fi

echo "== 4/5 finding your folders"
find_one() { find -L "$HOME/proj" -not -path "*/processed/*" -not -path "*/powerbi_data/*" "$@" 2>/dev/null | head -1; }
LOAD=$(find_one -path "*day10_pipeline*" -name load_staging.py)
EXPORT=$(find_one -path "*day10_pipeline*" -name export_for_powerbi.py)
DAGFILE=$(find_one -path "*day10_pipeline*" -name wafer_pipeline_daily.py)
SPARK=$(find_one -name spark_sensor_hourly.py)
DBTYML=$(find_one -name dbt_project.yml -path "*wafer_dbt*")
RAWCSV=$(find_one -name production_system_export.csv -path "*raw_sources_full*")
for v in LOAD EXPORT DAGFILE SPARK DBTYML RAWCSV; do
  if [ -z "${!v}" ]; then echo "ERROR: could not find the file for $v under ~/proj. Check that you extracted the zips into the project folder."; exit 1; fi
done
GATEWAY=$(ip route 2>/dev/null | awk '/default/ {print $3; exit}')

echo "== 5/5 writing ~/airflow_env.sh"
cat > "$HOME/airflow_env.sh" <<ENVEOF
# Source this file in every new Ubuntu terminal:   source ~/airflow_env.sh
export AIRFLOW_HOME="\$HOME/airflow"
export AIRFLOW__CORE__DAGS_FOLDER="$(dirname "$DAGFILE")"
export AIRFLOW__CORE__LOAD_EXAMPLES=False
export WAFER_PROJECT_DIR="\$HOME/proj"
export WAFER_RAW_DIR="$(dirname "$RAWCSV")"
export WAFER_DBT_DIR="$(dirname "$DBTYML")"
export WAFER_LOAD_STAGING="$LOAD"
export WAFER_SPARK_JOB="$SPARK"
export WAFER_EXPORT_SCRIPT="$EXPORT"
export WAFER_PROCESSED_DIR="\$HOME/af_processed"         # kept inside Linux: thousands of small files are much faster here than on C:
export WAFER_POWERBI_DIR="\$HOME/proj/powerbi_data"
export WAFER_PYTHON="\$HOME/tools/bin/python"
export WAFER_DBT="\$HOME/tools/bin/dbt"
export PATH="\$HOME/af/bin:\$PATH"
# MySQL runs on Windows. 127.0.0.1 works if WSL uses mirrored networking; otherwise the Windows host address is used.
export DB_HOST="\${DB_HOST:-${GATEWAY:-127.0.0.1}}"
export DB_USER="\${DB_USER:-airflow}"
# set the password yourself in the terminal:   export DB_PASSWORD='...'
ENVEOF
echo
echo "Done. Found:"; echo "  DAG folder : $(dirname "$DAGFILE")"; echo "  dbt project: $(dirname "$DBTYML")"; echo "  raw files  : $(dirname "$RAWCSV")"
echo "Next:  source ~/airflow_env.sh"
