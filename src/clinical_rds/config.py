from __future__ import annotations

import os
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings (env + optional `.env`)."""

    model_config = SettingsConfigDict(
        env_prefix="CLINICAL_RDS_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = Field(
        default="sqlite:///./clinical_rds.sqlite",
        description="SQLAlchemy database URL",
    )
    log_level: str = Field(default="INFO", description="Logging level")


@lru_cache
def get_settings() -> Settings:
    # Allow DATABASE_URL without prefix for convenience
    url = os.environ.get("CLINICAL_RDS_DATABASE_URL") or os.environ.get("DATABASE_URL")
    if url:
        return Settings(database_url=url)
    return Settings()
