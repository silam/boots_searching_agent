

class Settings():
    def __init__(self):
        self.debug = True
        self.database_url = "sqlite:///./test.db"

        self.secret_key = "supersecretkey"
        self.algorithm = "HS256"
        self.access_token_expire_minutes = 30
        self.refresh_token_expire_minutes = 1440  # 1 day



def get_settings() -> Settings:
    return Settings()