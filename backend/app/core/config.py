"""Environment-backed application settings."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "DATASTRAW Smart Roster Management System"
    api_prefix: str = "/api"
    environment: str = "development"
    mongo_uri: str = "mongodb://localhost:27017"
    mongo_database: str = "datastraw_roster"
    log_level: str = "INFO"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
