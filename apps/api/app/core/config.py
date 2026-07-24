from functools import lru_cache
from typing import Literal
from uuid import UUID

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    environment: Literal["development", "test", "production"] = "development"
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/specdriven"
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_cors_origins: str = "http://localhost:3000"
    auth_mode: Literal["development"] = "development"
    dev_user_id: UUID = UUID("00000000-0000-0000-0000-000000000001")
    storage_root: str = "./uploads"
    max_upload_bytes: int = 10 * 1024 * 1024
    openai_api_key: str | None = None
    openai_model: str = "gpt-5.6-terra"
    llm_provider: Literal["openai", "fake"] = "fake"
    llm_timeout_seconds: float = 60.0

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.api_cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
