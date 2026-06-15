"""Centralised settings loaded from environment variables / .env."""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration. Every field can be overridden via an env var."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Database
    database_url: str = "postgresql+psycopg://pipeline:pipeline@localhost:5432/mini_data_pipeline"

    # Observability
    log_level: str = "INFO"

    # dim_date seed range (inclusive)
    dim_date_start: str = "2020-01-01"
    dim_date_end: str = "2030-12-31"

    # Source APIs
    frankfurter_base_url: str = "https://api.frankfurter.dev/v1"
    coingecko_base_url: str = "https://api.coingecko.com/api/v3"
    coingecko_per_page: int = 100
    http_timeout: float = 10.0


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
