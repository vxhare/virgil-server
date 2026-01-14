"""Server configuration from environment variables."""
from pydantic_settings import BaseSettings
from typing import Optional
from functools import lru_cache


class Settings(BaseSettings):
    """Server settings loaded from environment."""

    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False

    # Database
    database_url: str = "sqlite+aiosqlite:///./virgil.db"

    # Security
    secret_key: str = "change-this-in-production"
    admin_api_key: str = "change-this-admin-key"

    # API Keys for clients
    azure_speech_key: str = ""
    azure_speech_region: str = "eastus"
    anthropic_api_key: str = ""

    # Updates
    latest_version: str = "0.1.0"
    update_download_url: str = ""
    update_required: bool = False
    update_changelog: str = ""

    # Optional integrations
    sentry_dsn: Optional[str] = None

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
