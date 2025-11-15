from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "MAX Compassion Loop"
    api_prefix: str = "/api/v1"
    db_url: str = "sqlite:///./compassion.db"
    debug: bool = True
    allowed_origins: List[str] = ["*"]
    max_bot_token: str | None = None

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache
def get_settings() -> Settings:
    return Settings()
