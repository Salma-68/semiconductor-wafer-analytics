"""Day 12: creates the S3 bucket with the project's security settings and zone layout.

Creates : a private bucket, public access blocked, versioning on, default encryption (SSE-S3), lifecycle rules, TLS-only bucket policy,
          and the four zones raw/ processed/ rejected/ audit/
Setup   : pip install boto3 ; configure credentials once with  aws configure  (an IAM user with S3 admin rights for this one-off setup)
Run     : python setup_s3.py --bucket wafer-yield-<your-initials>-2026 --region ap-south-1 --dry-run     (preview, no AWS needed)
          python setup_s3.py --bucket wafer-yield-<your-initials>-2026 --region ap-south-1               (create it)
Bucket names are global: choose a unique one (lower case, digits, hyphens).
"""
import argparse, json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ZONES = ["raw/", "processed/", "rejected/", "audit/"]

def load(name, bucket): return json.loads((HERE / "iam" / name).read_text().replace("BUCKET_NAME", bucket))

def render(bucket):
    """Writes the IAM/bucket policies with the real bucket name into aws/rendered/ (ready for aws iam create-policy)."""
    out = HERE / "rendered"; out.mkdir(exist_ok=True)
    for n in ("etl_writer_policy.json", "bi_reader_policy.json", "bucket_policy.json", "lifecycle.json"):
        (out / n).write_text(json.dumps(load(n, bucket), indent=2))
    return out

def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--bucket", required=True); ap.add_argument("--region", default="ap-south-1"); ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv); b = a.bucket
    steps = [("Create private bucket", f"{b} in {a.region}"), ("Block all public access", "4 settings on"), ("Turn on versioning", "raw files can never be silently overwritten"),
             ("Default encryption", "SSE-S3 (AES-256)"), ("Lifecycle rules", ", ".join(r["ID"] for r in load("lifecycle.json", b)["Rules"])),
             ("Create zones", ", ".join(ZONES)), ("Bucket policy (applied last)", "deny any request that is not HTTPS")]
    out = render(b)
    if a.dry_run:
        print(f"DRY RUN - nothing is created. Region {a.region}\n")
        for i, (s, d) in enumerate(steps, 1): print(f"{i}. {s}: {d}")
        print(f"\nPolicy files with your bucket name written to {out}")
        return 0
    import boto3
    s3 = boto3.client("s3", region_name=a.region)
    kw = {} if a.region == "us-east-1" else {"CreateBucketConfiguration": {"LocationConstraint": a.region}}
    s3.create_bucket(Bucket=b, **kw); print("1. bucket created")
    s3.put_public_access_block(Bucket=b, PublicAccessBlockConfiguration={"BlockPublicAcls": True, "IgnorePublicAcls": True, "BlockPublicPolicy": True, "RestrictPublicBuckets": True}); print("2. public access blocked")
    s3.put_bucket_versioning(Bucket=b, VersioningConfiguration={"Status": "Enabled"}); print("3. versioning on")
    s3.put_bucket_encryption(Bucket=b, ServerSideEncryptionConfiguration={"Rules": [{"ApplyServerSideEncryptionByDefault": {"SSEAlgorithm": "AES256"}}]}); print("4. encryption on")
    s3.put_bucket_lifecycle_configuration(Bucket=b, LifecycleConfiguration=load("lifecycle.json", b)); print("5. lifecycle rules set")
    for z in ZONES: s3.put_object(Bucket=b, Key=z, Body=b"")
    print("6. zones created:", ", ".join(ZONES))
    s3.put_bucket_policy(Bucket=b, Policy=json.dumps(load("bucket_policy.json", b))); print("7. bucket policy set (HTTPS only) - applied last"); print("Done.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
