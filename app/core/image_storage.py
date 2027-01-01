from functools import lru_cache
from pathlib import PurePosixPath

import boto3

from app.core.config import Settings


@lru_cache(maxsize=4)
def _s3_client(region: str):
    return boto3.client("s3", region_name=region)


def validate_image_settings(settings: Settings) -> None:
    if settings.image_storage == "local" and not (settings.raw_dir / "images").is_dir():
        raise ValueError(f"Local image directory does not exist: {settings.raw_dir / 'images'}")
    if settings.image_storage == "s3" and (
        not settings.s3_image_bucket.strip() or not settings.aws_region.strip()
    ):
        raise ValueError("S3_IMAGE_BUCKET and AWS_REGION are required for S3 image storage")


@lru_cache(maxsize=4)
def _s3_image_keys(bucket: str, region: str) -> frozenset[str]:
    paginator = _s3_client(region).get_paginator("list_objects_v2")
    pages = paginator.paginate(Bucket=bucket, Prefix="images/")
    return frozenset(obj["Key"] for page in pages for obj in page.get("Contents", []))


def list_s3_images(settings: Settings) -> frozenset[str]:
    validate_image_settings(settings)
    return _s3_image_keys(settings.s3_image_bucket, settings.aws_region)


def read_image(settings: Settings, path: str) -> bytes:
    parts = PurePosixPath(path).parts
    if "\\" in path or len(parts) < 2 or parts[0] != "images" or any(
        part in (".", "..") for part in path.split("/")
    ):
        raise ValueError(f"Invalid catalog image path: {path!r}")

    if settings.image_storage == "local":
        return (settings.raw_dir / path).read_bytes()

    validate_image_settings(settings)
    response = _s3_client(settings.aws_region).get_object(
        Bucket=settings.s3_image_bucket, Key=path
    )
    body = response["Body"]
    try:
        return body.read()
    finally:
        body.close()
