

from pathlib import Path
from pydantic_settings import BaseSettings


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

    # ---- cache
    redis_url: str | None = None  # e.g. redis://redis:6379/0 ; None -> in-process TTL cache
    cache_ttl_s: int = 600    
    
    
    
    # Directory for raw data files.
    @property
    def raw_dir(self) -> Path:
        return self.data_dir / "raw"

 

def get_settings() -> Settings: 
    return Settings()