from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    db_url: str = "mysql+aiomysql://memory:memory@127.0.0.1:3306/memory"
    session_days: int = 7
    storage_dir: str = "storage"
    upload_url_prefix: str = "/uploads"
    cookie_name: str = "session_id"
    cookie_secure: bool = False  # 生产环境（HTTPS）置 true
    max_upload_mb: int = 10
    env: str = "dev"


settings = Settings()
