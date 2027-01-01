import io
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest
from botocore.exceptions import ClientError
from fastapi import FastAPI
from fastapi.testclient import TestClient
from PIL import Image

from app.api.main import get_catalog_image, state
from app.core.config import Settings
from app.core.image_storage import _s3_image_keys, list_s3_images, read_image, validate_image_settings
from app.core.models import ProductImage
from app.ingestion.pipeline import index_images


def image_bytes():
    buffer = io.BytesIO()
    Image.new("RGB", (2, 2), "red").save(buffer, format="PNG")
    return buffer.getvalue()


def test_s3_image_read_uses_catalog_key_and_closes_body():
    body = io.BytesIO(image_bytes())
    client = Mock()
    client.get_object.return_value = {"Body": body}
    settings = Settings(image_storage="s3", s3_image_bucket="test-bucket", aws_region="us-east-1")
    with patch("app.core.image_storage._s3_client", return_value=client):
        assert read_image(settings, "images/BOOT-001/photo.png") == image_bytes()
    client.get_object.assert_called_once_with(Bucket="test-bucket", Key="images/BOOT-001/photo.png")
    assert body.closed


def test_s3_listing_paginates_images_prefix():
    client = Mock()
    paginator = client.get_paginator.return_value
    paginator.paginate.return_value = [
        {"Contents": [{"Key": "images/a.png"}]},
        {"Contents": [{"Key": "images/b.png"}]},
        {},
    ]
    settings = Settings(image_storage="s3", s3_image_bucket="test-bucket", aws_region="us-east-1")
    _s3_image_keys.cache_clear()
    try:
        with patch("app.core.image_storage._s3_client", return_value=client):
            assert list_s3_images(settings) == {"images/a.png", "images/b.png"}
        paginator.paginate.assert_called_once_with(Bucket="test-bucket", Prefix="images/")
    finally:
        _s3_image_keys.cache_clear()


@pytest.mark.parametrize("path", ["../secret", "images/../secret", "images\\secret", "/images/x"])
def test_invalid_image_keys_are_rejected(path):
    with pytest.raises(ValueError, match="Invalid catalog image path"):
        read_image(Settings(image_storage="s3"), path)


def test_s3_configuration_required_even_for_empty_catalog():
    with pytest.raises(ValueError, match="S3_IMAGE_BUCKET"):
        index_images(Settings(image_storage="s3"), Mock(), Mock(), [])


def test_local_directory_must_exist(tmp_path):
    with pytest.raises(ValueError, match="Local image directory"):
        validate_image_settings(Settings(data_dir=tmp_path))


def test_index_images_reads_s3_and_does_not_skip_missing_local_files(tmp_path):
    settings = Settings(data_dir=tmp_path, image_storage="s3",
                        s3_image_bucket="bucket", aws_region="us-east-1")
    image = ProductImage(path="images/BOOT-001/photo.png", view="side")
    boot = SimpleNamespace(images=[image])
    store, embedder = Mock(), Mock()
    embedder.embed_images.return_value = [[0.1, 0.2]]
    with patch("app.ingestion.pipeline.list_s3_images", return_value={image.path}), \
            patch("app.ingestion.pipeline.read_image", return_value=image_bytes()) as read:
        assert index_images(settings, store, embedder, [boot]) == 1
    read.assert_called_once_with(settings, image.path)
    assert embedder.embed_images.call_args.args[0][0].mode == "RGB"
    store.upsert_images.assert_called_once_with([(boot, image)], [[0.1, 0.2]])


def test_s3_read_errors_fail_indexing():
    settings = Settings(image_storage="s3", s3_image_bucket="bucket", aws_region="us-east-1")
    boot = SimpleNamespace(images=[ProductImage(path="images/BOOT-001/missing.png")])
    error = ClientError({"Error": {"Code": "AccessDenied", "Message": "denied"}}, "GetObject")
    with patch("app.ingestion.pipeline.list_s3_images", return_value={"images/BOOT-001/missing.png"}), \
            patch("app.ingestion.pipeline.read_image", side_effect=error):
        with pytest.raises(ClientError, match="AccessDenied"):
            index_images(settings, Mock(), Mock(), [boot])


def test_s3_missing_images_are_reported_and_skipped(caplog):
    settings = Settings(image_storage="s3", s3_image_bucket="bucket", aws_region="us-east-1")
    boot = SimpleNamespace(images=[
        ProductImage(path="images/available.png"),
        ProductImage(path="images/missing.png"),
    ])
    with patch("app.ingestion.pipeline.list_s3_images", return_value={"images/available.png"}), \
            patch("app.ingestion.pipeline.read_image", return_value=image_bytes()):
        assert index_images(settings, Mock(), Mock(), [boot]) == 1
    assert "Skipping 1 missing S3 catalog images" in caplog.text
    assert "images/missing.png" in caplog.text


def test_s3_empty_bucket_does_not_silently_index_no_images():
    settings = Settings(image_storage="s3", s3_image_bucket="bucket", aws_region="us-east-1")
    boot = SimpleNamespace(images=[ProductImage(path="images/missing.png")])
    with patch("app.ingestion.pipeline.list_s3_images", return_value=frozenset()):
        with pytest.raises(ValueError, match="No catalog images"):
            index_images(settings, Mock(), Mock(), [boot])


def test_s3_image_endpoint_only_serves_catalog_entries():
    test_app = FastAPI()
    test_app.add_api_route("/images/{image_path:path}", get_catalog_image, methods=["GET"])
    boot = SimpleNamespace(images=[ProductImage(path="images/BOOT-001/photo.png")])
    agent = SimpleNamespace(engine=SimpleNamespace(catalog={"BOOT-001": boot}))
    with patch.object(state, "agent", agent, create=True), \
            patch("app.api.main.read_image", return_value=b"image") as read, \
            TestClient(test_app) as client:
        response = client.get("/images/BOOT-001/photo.png")
        assert response.status_code == 200
        assert response.content == b"image"
        assert response.headers["content-type"] == "image/png"
        assert client.get("/images/private.txt").status_code == 404
        assert read.call_count == 1


def test_s3_image_endpoint_reports_missing_objects():
    test_app = FastAPI()
    test_app.add_api_route("/images/{image_path:path}", get_catalog_image, methods=["GET"])
    boot = SimpleNamespace(images=[ProductImage(path="images/missing.png")])
    agent = SimpleNamespace(engine=SimpleNamespace(catalog={"BOOT-001": boot}))
    error = ClientError({"Error": {"Code": "NoSuchKey", "Message": "missing"}}, "GetObject")
    with patch.object(state, "agent", agent, create=True), \
            patch("app.api.main.read_image", side_effect=error), \
            TestClient(test_app) as client:
        assert client.get("/images/missing.png").status_code == 404


def test_s3_image_endpoint_checks_missing_keys_before_get():
    test_app = FastAPI()
    test_app.add_api_route("/images/{image_path:path}", get_catalog_image, methods=["GET"])
    boot = SimpleNamespace(images=[ProductImage(path="images/missing.png")])
    agent = SimpleNamespace(engine=SimpleNamespace(catalog={"BOOT-001": boot}))
    settings = Settings(image_storage="s3", s3_image_bucket="bucket", aws_region="us-east-1")
    with patch.object(state, "agent", agent, create=True), \
            patch("app.api.main.settings", settings), \
            patch("app.api.main.list_s3_images", return_value=frozenset()), \
            patch("app.api.main.read_image") as read, \
            TestClient(test_app) as client:
        assert client.get("/images/missing.png").status_code == 404
        read.assert_not_called()
