# Day 11 - KPI and pipeline-status API

A small read-only Flask API over the dbt marts (MySQL schema `wafer_mart`).

## Run (PowerShell, in your project folder)
```
pip install flask pymysql cryptography
$env:API_KEY     = "choose-a-long-random-key"
$env:DB_USER     = "root"              # or bi_reader (read only)
$env:DB_PASSWORD = "your_mysql_password"
python api\app.py
```
It listens on http://127.0.0.1:5000. Check it: open http://127.0.0.1:5000/health in a browser.

## Endpoints (all GET; every /api/v1 call needs the header `X-API-Key`)
| Endpoint | Parameters | Returns |
|---|---|---|
| /health | none (no key needed) | API and database status |
| /api/v1/kpis/summary | from, to (YYYY-MM-DD), shift (A/B/C), product, equipment | yield, first-pass yield, scrap rate, wafers, cycle time |
| /api/v1/kpis/yield-by-equipment | from, to, limit (1-50), order (asc/desc) | tools ranked by yield |
| /api/v1/kpis/equipment/{tool}/oee | from, to | availability, performance, quality, OEE, failures, MTBF, MTTR |
| /api/v1/lots/at-risk | priority (High/Medium/Low/Unassigned), limit (1-100) | lots under target with no buffer |
| /api/v1/pipeline/status | none | rows read, rejected and clean per source; rejected rows by rule |

Success response: `{"data": ..., "meta": {"params": ..., "elapsed_ms": ...}}`.
Error response: `{"error": {"code": "...", "message": "..."}}` with status 400 (bad parameter), 401 (missing or wrong key), 404 (unknown tool, product or endpoint), 405 (not GET), 503 (database down).

## Test with Postman
1. Postman > **Import** > select both files in the `postman` folder (the collection and the environment).
2. Choose the environment "Wafer API - local" and set `api_key` to the same key you used above (leave base_url as is).
3. Click the collection's **Run** button > **Run Wafer KPI and Pipeline Status API**. Expect 18 requests and 96 passed tests; take a screenshot.

Command-line alternative: `npm install -g newman`, then
`newman run postman\Wafer_KPI_API.postman_collection.json -e postman\Wafer_API_local.postman_environment.json`

`evidence/newman_run.txt` is the output of this collection on the full data: 18 requests, 96 assertions, 0 failed, average response 24 ms.

## Design notes
- The key is compared in constant time and is read from an environment variable, never stored in the code or the collection.
- Parameters are validated before any query runs, and queries use bound parameters, so there is no SQL injection.
- Responses come from the pre-built KPI tables, so they take milliseconds (the dbt models carry primary keys and indexes for this).
- `at_risk` means: finished under its pro-rated production target with zero days of buffer before the due date. The data only contains completed lots.
