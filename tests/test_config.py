import os
import unittest
from pathlib import Path
from unittest.mock import patch

import pytest
from botocore.exceptions import ClientError

from app.core.config import Settings, _load_aws_secrets, get_settings


class SettingsPathsTest(unittest.TestCase):
    def test_raw_dir_is_project_data_directory_with_synchronous_file_checks(self):
        raw_dir = Settings().raw_dir

        self.assertEqual(raw_dir, Path(__file__).resolve().parent.parent / "data" / "raw")
        self.assertIs((raw_dir / "nonexistent-file").is_file(), False)


@pytest.fixture(autouse=True)
def clear_secret_cache(monkeypatch):
    _load_aws_secrets.cache_clear()
    monkeypatch.delenv("AWS_SECRETS_MANAGER_SECRET_ID", raising=False)
    monkeypatch.delenv("AWS_REGION", raising=False)
    yield
    _load_aws_secrets.cache_clear()


def test_local_settings_do_not_call_secrets_manager(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "local-key")

    with patch("boto3.client") as client:
        settings = get_settings()

    assert settings.anthropic_api_key == "local-key"
    client.assert_not_called()


def test_secrets_manager_values_override_environment_and_are_cached(monkeypatch):
    monkeypatch.setenv("AWS_SECRETS_MANAGER_SECRET_ID", "boots/backend")
    monkeypatch.setenv("AWS_REGION", "us-east-1")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "local-key")
    monkeypatch.setenv("HF_TOKEN", "")
    with patch("boto3.client") as client:
        client.return_value.get_secret_value.return_value = {
            "SecretString": (
                '{"ANTHROPIC_API_KEY":"remote-key","QDRANT_API_KEY":"qdrant-key",'
                '"HF_TOKEN":"hf-key","REDIS_URL":"redis://redis:6379/0"}'
            )
        }
        settings = get_settings()
        get_settings()

    assert settings.anthropic_api_key == "remote-key"
    assert settings.qdrant_api_key == "qdrant-key"
    assert settings.redis_url == "redis://redis:6379/0"
    assert os.environ["HF_TOKEN"] == "hf-key"
    client.assert_called_once_with("secretsmanager", region_name="us-east-1")
    client.return_value.get_secret_value.assert_called_once_with(SecretId="boots/backend")


@pytest.mark.parametrize(
    "response",
    [
        {"SecretBinary": b"data"},
        {"SecretString": "invalid"},
        {"SecretString": "[]"},
        {"SecretString": "{}"},
        {"SecretString": '{"UNKNOWN":"value"}'},
        {"SecretString": '{"HF_TOKEN":""}'},
        {"SecretString": '{"ANTHROPIC_API_KEY":123}'},
    ],
)
def test_invalid_secrets_fail_closed(monkeypatch, response):
    monkeypatch.setenv("AWS_SECRETS_MANAGER_SECRET_ID", "boots/backend")
    monkeypatch.setenv("AWS_REGION", "us-east-1")
    with patch("boto3.client") as client:
        client.return_value.get_secret_value.return_value = response
        with pytest.raises(ValueError):
            get_settings()


def test_secret_retrieval_error_does_not_fall_back(monkeypatch):
    monkeypatch.setenv("AWS_SECRETS_MANAGER_SECRET_ID", "boots/backend")
    monkeypatch.setenv("AWS_REGION", "us-east-1")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "local-key")
    error = ClientError({"Error": {"Code": "AccessDeniedException", "Message": "denied"}}, "GetSecretValue")
    with patch("boto3.client") as client:
        client.return_value.get_secret_value.side_effect = error
        with pytest.raises(ClientError, match="AccessDeniedException"):
            get_settings()


def test_secrets_manager_requires_region(monkeypatch):
    monkeypatch.setenv("AWS_SECRETS_MANAGER_SECRET_ID", "boots/backend")
    with pytest.raises(ValueError, match="AWS_REGION"):
        get_settings()


if __name__ == "__main__":
    unittest.main()
