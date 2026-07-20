"""
Central application configuration.
All environment-driven settings live here — nowhere else in the codebase
should call os.environ directly.
"""
from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # --- App ---
    APP_NAME: str = "Enterprise Digital Business Platform"
    APP_ENV: str = "development"  # development | staging | production
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"

    # --- Security / Auth ---
    SECRET_KEY: str = "CHANGE_ME_IN_PRODUCTION"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # --- Database ---
    DATABASE_URL: str = "postgresql+psycopg2://postgres:postgres@localhost:5432/edbp"
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20
    DB_ECHO: bool = False

    # --- Multi-tenancy ---
    # "shared" = single DB, tenant_id column filter (used here)
    # "schema" = one Postgres schema per tenant (future upgrade path)
    TENANCY_MODE: str = "shared"

    # --- Redis / Caching (used from Phase 6 onward) ---
    REDIS_URL: str = "redis://localhost:6379/0"

    # --- File storage (local disk in this phase; swap for S3/GCS later) ---
    STORAGE_ROOT: str = "./storage_data"

    # --- CORS ---
    CORS_ORIGINS: List[str] = ["*"]

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    """Cached settings accessor — import this, not Settings() directly."""
    return Settings()


settings = get_settings()
