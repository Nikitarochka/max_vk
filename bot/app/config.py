from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "MAX Compassion Loop Bot"
    backend_base_url: str = "http://localhost:8000/api/v1"
    backend_token: str = "local-demo"
    bot_token: str = "local-demo"
    max_api_base_url: str = "https://platform-api.max.ru"
    long_poll_timeout: int = 25
    long_poll_limit: int = 50
    long_poll_retry_delay: float = 5.0
    webhook_secret_header: str = "X-MAX-BOT-TOKEN"
    state_db_url: str = "sqlite:///./bot_state.db"
    focus_options: List[str] = [
        "соцподдержка",
        "экология",
        "инклюзия",
        "цифровые навыки",
        "ментальное здоровье",
    ]
    mode_options: List[str] = ["online", "offline", "hybrid"]

    class Config:
        env_file = "bot/.env"
        env_file_encoding = "utf-8"


@lru_cache
def get_settings() -> Settings:
    return Settings()
