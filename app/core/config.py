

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


def get_settings() -> Settings:
    return Settings()