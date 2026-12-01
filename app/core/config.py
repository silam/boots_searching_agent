

from pathlib import Path


class Settings():
    def __init__(self):
        self.debug = True
        self.database_url = "sqlite:///./test.db"

        self.secret_key = "supersecretkey"
        self.algorithm = "HS256"
        self.access_token_expire_minutes = 30
        self.refresh_token_expire_minutes = 1440  # 1 day
        self.chunk_size = 320
        self.chunk_overlap = 60
        self.embedding_backend = "clip"
        self.text_model = "sentence-transformers/all-MiniLM-L6-v2"
        self.clip_model = "ViT-B-32"
        self.clip_pretrained = "laion2b_s34b_b79k"

        # ---- vector DB (Qdrant)
        # ":memory:" -> embedded, in-process Qdrant (tests / quick demo)
        # "http://qdrant:6333" -> Docker Compose service; "https://xxx.cloud.qdrant.io" -> Qdrant Cloud
        self.qdrant_url: str = ":memory:"    
        self.qdrant_api_key: str | None = None
        self.text_collection: str = "boot_text_chunks"
        self.image_collection: str = "boot_images"
        # ---- directories for raw and processed data
        self.data_dir: Path = Path(__file__).resolve().parent.parent.parent / "data"

    @property
    # Directory for raw data files.
    def raw_dir(self) -> Path:
        return self.data_dir / "raw"

 

def get_settings() -> Settings: 
    return Settings()