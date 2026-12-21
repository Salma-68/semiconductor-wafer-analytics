# Day 12 - AWS: S3 data lake, IAM least privilege, deployment record

![design](cloud_architecture.png)

| Component | Status | What it does |
|---|---|---|
| S3 bucket with zones raw / processed / rejected / audit | **Built and tested** (`setup_s3.py`) | private, versioned, encrypted, HTTPS only, lifecycle rules |
| IAM policies (`iam/`) | **Built** | `etl_writer`: read/write zones, cannot delete raw. `bi_reader`: read processed only |
| Upload of raw files and PySpark output | **Built and tested** (`upload_to_s3.py`) | raw/<source>/ingestion_date=... and processed/<dataset>/date=/equipment=/ |
| EC2 (pipeline host) and RDS MySQL | Design only | run `run_pipeline.py`/Airflow, dbt, Spark; host the warehouse |
| CloudWatch and AWS Budgets | Design only | logs, failure alarm, cost alert |

The scripts were tested against a simulated AWS (all settings read back correctly, objects were encrypted). They were not run against a real AWS account, so
state "deployed" in your report only if you run them yourself (steps below).

## No AWS account yet? (still valid evidence)
Run the two dry-run commands in step 3: they print exactly what would be created and uploaded, and write your policy files with the bucket name filled in.
Submit that output, the `iam/` policies and the diagram, and describe it as a tested design that has not been deployed.

## Deploy for real (about 20 minutes)
1. **Account**: create an AWS account (free tier). Turn on billing alerts: Billing > Budgets > create a 5 USD monthly budget with an email alert.
   Create an IAM user for yourself (not the root account) with programmatic access, then in PowerShell:
   `winget install Amazon.AWSCLI`, reopen the terminal, `aws configure` (key, secret, region `ap-south-1`). Never put the keys in a file you submit.
2. `pip install boto3`
3. Choose a unique bucket name (lower case, e.g. `wafer-yield-salma-2026`) and run, from this folder:
```
python setup_s3.py --bucket wafer-yield-salma-2026 --region ap-south-1 --dry-run
python setup_s3.py --bucket wafer-yield-salma-2026 --region ap-south-1
python upload_to_s3.py --bucket wafer-yield-salma-2026 --raw-dir "C:\Users\salma\Downloads\SEMICONDUCTOR PROJECT\raw_sources_full\raw_sources_full" --processed-dir "C:\Users\salma\Downloads\SEMICONDUCTOR PROJECT\processed" --dry-run
python upload_to_s3.py --bucket wafer-yield-salma-2026 --raw-dir "..." --processed-dir "..." --processed-limit 300
```
`--processed-limit 300` uploads only 300 Parquet files for a quick proof (the full set is about 11,000 small files; omit the limit to upload all of it).
4. Create the IAM policies from the rendered files (written to `rendered\` by step 3):
```
aws iam create-policy --policy-name wafer-etl-writer --policy-document file://rendered/etl_writer_policy.json
aws iam create-policy --policy-name wafer-bi-reader  --policy-document file://rendered/bi_reader_policy.json
```
Attach `wafer-etl-writer` to the IAM user or role that runs the pipeline. Do not give it S3 admin rights.
5. **Verify and screenshot**: S3 console > your bucket: Objects (zones), Properties (versioning on, default encryption on), Permissions (Block public access: all on, bucket policy),
   Management (5 lifecycle rules). Also `aws s3 ls s3://wafer-yield-salma-2026/ --recursive --human-readable --summarize` and the IAM policy page.
6. **Tear down when finished** (stops any cost): S3 console > bucket > Empty, then Delete. A versioned bucket needs "Empty" so old versions go too.

## Security design (explain this in the presentation)
- Private bucket, all four public-access blocks on, HTTPS-only policy, SSE-S3 encryption by default.
- Least privilege: the pipeline role can add raw files but never delete them (explicit Deny); BI can only read `processed/`.
- Versioning means a re-uploaded raw file never silently replaces the original.
- Data is synthetic, so no real manufacturing data is exposed (brief risk "sensitive manufacturing data").

## Cost control (brief risk "cloud cost growth")
Small development resources (t3.small, db.t3.micro), lifecycle rules (raw to cheaper storage after 30 days, rejected/audit/tmp expire), a budget alert,
and a start/stop schedule for EC2 and RDS (EventBridge Scheduler: stop at night, start at 06:00, matching the daily pipeline).
