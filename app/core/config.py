

import json
import os
from functools import lru_cache
from pathlib import Path
from typing import Literal
from dotenv import dotenv_values
from pydantic_settings import BaseSettings


_ENV_FILE = Path(__file__).resolve().parents[2] / ".env"

_SECRET_FIELDS = {
    "ANTHROPIC_API_KEY": "anthropic_api_key",
    "QDRANT_API_KEY": "qdrant_api_key",
    "REDIS_URL": "redis_url",
    "DATABASE_URL": "database_url",
    "SECRET_KEY": "secret_key",
}


@lru_cache(maxsize=1)
def _load_aws_secrets(secret_id: str, region: str) -> dict[str, str]:
    import boto3

    response = boto3.client("secretsmanager", region_name=region).get_secret_value(
        SecretId=secret_id
    )
    secret_string = response.get("SecretString")
    if not isinstance(secret_string, str):
        raise ValueError("Secrets Manager secret must contain a JSON SecretString")
    try:
        values = json.loads(secret_string)
    except json.JSONDecodeError:
        raise ValueError("Secrets Manager secret must contain a JSON object") from None
    if not isinstance(values, dict) or not values:
        raise ValueError("Secrets Manager secret must contain a non-empty JSON object")
    if values.keys() - (_SECRET_FIELDS.keys() | {"HF_TOKEN"}):
        raise ValueError("Secrets Manager secret contains unsupported keys")
    if any(not isinstance(value, str) or not value.strip() for value in values.values()):
        raise ValueError("Secrets Manager secret values must be non-empty strings")
    return values


class Settings(BaseSettings):
    debug: bool = True
    database_url: str = "sqlite:///./test.db"

    secret_key: str = "supersecretkey"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_minutes: int = 1440  # 1 day
    chunk_size: int = 320
    chunk_overlap: int = 60
    embedding_backend: str = "clip"
    text_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    clip_model: str = "ViT-B-32"
    clip_pretrained: str = "laion2b_s34b_b79k"
    cors_origins: str = "*"             # comma-separated list in production
    candidate_k: int = 40        # how many chunks each retriever
    max_query_length: int = 512
    max_query_images: int = 5    # photos a shopper may upload at once
        
    # ---- guardrails
    max_query_chars: int = 500
    max_image_bytes: int = 5 * 1024 * 1024
        
    # ---- LLM (Anthropic). No key -> deterministic rule-based fallback, so demos never break.
       
    anthropic_api_key: str | None = None
    llm_model: str = "claude-haiku-5-5"
    llm_max_tokens: int = 3000
    llm_timeout_s: float = 20.0
    llm_input_cost_per_mtok: float = 1.0
    llm_output_cost_per_mtok: float = 5.0


    # ---- vector DB (Qdrant)
    # ":memory:" -> embedded, in-process Qdrant (tests / quick demo)
    # "http://qdrant:6333" -> Docker Compose service; "https://xxx.cloud.qdrant.io" -> Qdrant Cloud
    qdrant_url: str = ":memory:"    
    qdrant_api_key: str | None = None
    text_collection: str = "boot_text_chunks"
    image_collection: str = "boot_images"
    # ---- directories for raw and processed data
    data_dir: Path = Path(__file__).resolve().parent.parent.parent / "data"
    image_storage: Literal["local", "s3"] = "local"
    s3_image_bucket: str = ""
    aws_region: str = ""

    # ---- cache
    redis_url: str | None = None  # e.g. redis://redis:6379/0 ; None -> in-process TTL cache
    cache_ttl_s: int = 600    
    
    
    
    # Directory for raw data files.
    @property
    def raw_dir(self) -> Path:
        return self.data_dir / "raw"

 

def get_settings() -> Settings:
    # Determine the environment and load settings accordingly.
    
    environment = os.environ.get("ENVIRONMENT", "").strip().lower()
    #print(f"############### Environment: {environment}")
    secret_id = os.environ.get("AWS_SECRETS_MANAGER_SECRET_ID", "").strip()
    #print(f"############### AWS Secrets Manager Secret ID: {secret_id}")
    
    if environment not in ("", "local", "production"):
        raise ValueError("ENVIRONMENT must be local or production")

    use_aws = environment == "production" or (not environment and bool(secret_id))
    #print(f"################# Use AWS: {use_aws}")
    if not use_aws:
        local_values = dotenv_values(_ENV_FILE)
        hf_token = local_values.get("HF_TOKEN")
        if "HF_TOKEN" not in os.environ and hf_token is not None:
            os.environ["HF_TOKEN"] = hf_token
        environment_keys = {key.lower() for key in os.environ}


        settings =  Settings(**{
            key.lower(): value
            for key, value in local_values.items()
            if value is not None
            and key.lower() in Settings.model_fields
            and key.lower() not in environment_keys
        })

        #print(f"############## Loaded local settings: {settings}")

        return Settings(**{
            key.lower(): value
            for key, value in local_values.items()
            if value is not None
            and key.lower() in Settings.model_fields
            and key.lower() not in environment_keys
        })

    if not secret_id:
        raise ValueError("AWS_SECRETS_MANAGER_SECRET_ID is required in production")

    region = os.environ.get("AWS_REGION", "").strip()
    if not region:
        raise ValueError("AWS_REGION is required when AWS Secrets Manager is enabled")
    values = _load_aws_secrets(secret_id, region)
    if "HF_TOKEN" in values:
        os.environ["HF_TOKEN"] = values["HF_TOKEN"]


    #print(f"############## Loaded AWS secrets: {values}")
    return Settings(image_storage="s3", **{
        field: values[key] for key, field in _SECRET_FIELDS.items() if key in values
    })