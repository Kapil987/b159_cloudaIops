import boto3
from app.config import settings

_client = boto3.client("s3", region_name=settings.AWS_REGION)


def upload_file(file_bytes: bytes, s3_key: str) -> None:
    _client.put_object(Bucket=settings.S3_BUCKET_NAME, Key=s3_key, Body=file_bytes)


def download_file(s3_key: str) -> bytes:
    response = _client.get_object(Bucket=settings.S3_BUCKET_NAME, Key=s3_key)
    return response["Body"].read()


def generate_presigned_url(s3_key: str, expires_in: int = 3600) -> str:
    """A temporary, browser-clickable link to the raw uploaded file — used
    as the citation URL for chunks from documents uploaded through the UI
    (s3_key is NULL for documents ingested via ingest.py's local CLI path,
    so those never call this)."""
    return _client.generate_presigned_url(
        "get_object",
        Params={"Bucket": settings.S3_BUCKET_NAME, "Key": s3_key},
        ExpiresIn=expires_in,
    )
