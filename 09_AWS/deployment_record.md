# Deployment record (fill in as you go)

| # | Step | Command or action | Result / evidence file | Date |
|---|---|---|---|---|
| 1 | AWS account, billing budget (5 USD) | Console > Billing > Budgets | screenshot | |
| 2 | IAM user and AWS CLI | `aws configure` | `aws sts get-caller-identity` output | |
| 3 | Dry run of bucket setup | `python setup_s3.py --bucket ... --dry-run` | terminal output | |
| 4 | Create bucket and settings | `python setup_s3.py --bucket ...` | terminal output, console screenshots | |
| 5 | Upload raw files | `python upload_to_s3.py ... --raw-dir ...` | `aws s3 ls` listing | |
| 6 | Upload processed output | `... --processed-dir ...` | `aws s3 ls` listing | |
| 7 | IAM policies | `aws iam create-policy ...` | policy page screenshot | |
| 8 | Teardown | Empty and delete the bucket | screenshot | |

Notes / problems met and how they were solved:
