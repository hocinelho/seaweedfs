"""Thin wrapper around the SeaweedFS S3 gateway, via boto3.

SeaweedFS speaks the S3 protocol, so the standard AWS SDK talks to it
directly - we just point it at the local endpoint and use path-style
addressing (no virtual-host bucket DNS on localhost).
"""
import boto3
from botocore.client import Config
from botocore.exceptions import ClientError

from config import (
    S3_ACCESS_KEY,
    S3_BUCKET,
    S3_ENDPOINT,
    S3_REGION,
    S3_SECRET_KEY,
)


def client():
    return boto3.client(
        "s3",
        endpoint_url=S3_ENDPOINT,
        aws_access_key_id=S3_ACCESS_KEY,
        aws_secret_access_key=S3_SECRET_KEY,
        region_name=S3_REGION,
        config=Config(
            signature_version="s3v4",
            s3={"addressing_style": "path"},
            retries={"max_attempts": 3, "mode": "standard"},
        ),
    )


def ensure_bucket(s3) -> None:
    try:
        s3.head_bucket(Bucket=S3_BUCKET)
    except ClientError:
        s3.create_bucket(Bucket=S3_BUCKET)


def upload(s3, key: str, path: str, content_type: str | None = None) -> None:
    """Stream a local file into the bucket (multipart handled automatically)."""
    extra = {"ContentType": content_type} if content_type else {}
    with open(path, "rb") as fh:
        s3.upload_fileobj(fh, S3_BUCKET, key, ExtraArgs=extra)
