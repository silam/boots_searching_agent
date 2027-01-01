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
def clear_secret_cache(monkeypatch, tmp_path):
    _load_aws_secrets.cache_clear()
    monkeypatch.setattr("app.core.config._ENV_FILE", tmp_path / ".env")
    monkeypatch.delenv("ENVIRONMENT", raising=False)
    monkeypatch.delenv("AWS_SECRETS_MANAGER_SECRET_ID", raising=False)
    monkeypatch.delenv("AWS_REGION", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("HF_TOKEN", raising=False)
    yield
    _load_aws_secrets.cache_clear()


def test_local_settings_load_dotenv_without_overriding_environment(monkeypatch, tmp_path):
    (tmp_path / ".env").write_text(
        "ANTHROPIC_API_KEY=dotenv-key\nHF_TOKEN=dotenv-token\nLLM_MODEL=dotenv-model\n"
        "AWS_SECRETS_MANAGER_SECRET_ID=ignored-local-id\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("ENVIRONMENT", "local")
    monkeypatch.setenv("AWS_SECRETS_MANAGER_SECRET_ID", "ignored-environment-id")
    monkeypatch.setenv("LLM_MODEL", "environment-model")
    with patch("boto3.client") as client:
        settings = get_settings()
        get_settings()

    assert settings.anthropic_api_key == "dotenv-key"
    assert settings.llm_model == "environment-model"
    assert os.environ["HF_TOKEN"] == "dotenv-token"
    client.assert_not_called()


def test_production_requires_secret_id_and_ignores_dotenv(monkeypatch, tmp_path):
    (tmp_path / ".env").write_text(
        "AWS_SECRETS_MANAGER_SECRET_ID=dotenv-id\nANTHROPIC_API_KEY=dotenv-key\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("AWS_REGION", "us-east-1")

    with pytest.raises(ValueError, match="AWS_SECRETS_MANAGER_SECRET_ID"):
        get_settings()


def test_production_ignores_local_dotenv(monkeypatch, tmp_path):
    (tmp_path / ".env").write_text("QDRANT_API_KEY=dotenv-key\n", encoding="utf-8")
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("AWS_SECRETS_MANAGER_SECRET_ID", "boots/backend")
    monkeypatch.setenv("AWS_REGION", "us-east-1")
    monkeypatch.delenv("QDRANT_API_KEY", raising=False)
    with patch("boto3.client") as client:
        client.return_value.get_secret_value.return_value = {
            "SecretString": '{"ANTHROPIC_API_KEY":"remote-key"}'
        }
        settings = get_settings()

    assert settings.anthropic_api_key == "remote-key"
    assert settings.qdrant_api_key is None
    assert settings.image_storage == "s3"


def test_unknown_environment_fails_explicitly(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "prodution")
    with pytest.raises(ValueError, match="ENVIRONMENT"):
        get_settings()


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
