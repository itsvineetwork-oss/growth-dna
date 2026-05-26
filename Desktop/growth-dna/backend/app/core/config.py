from pydantic_settings import BaseSettings
from pydantic import field_validator
from functools import lru_cache
from typing import Optional
import os


class Settings(BaseSettings):
    # App
    APP_ENV: str = "development"
    APP_NAME: str = "Growth DNA"
    API_VERSION: str = "v1"
    DEBUG: bool = False

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./growth_dna.db"

    # Firebase
    FIREBASE_PROJECT_ID: str = ""
    FIREBASE_CREDENTIALS_JSON: str = ""  # loaded from Secret Manager in prod
    FIREBASE_WEB_API_KEY: str = ""       # Firebase console → Project settings → Web API Key

    # Gemini AI
    GEMINI_API_KEY: str = "AIzaSyC4ZQ0F5pE8fEnCnpt0S5ggLz14t0jHGJ4"

    # Encryption (Fernet key for PII columns)
    FERNET_KEY: str = "v1p9_QWcMzR2L0t4PqB6N9H-D5M7V3Y1F4X0W8Z2L4M="

    # Security
    ALLOWED_ORIGINS: list[str] = ["http://localhost:5173", "http://localhost:3000"]
    RATE_LIMIT_EVENTS: str = "60/minute"
    RATE_LIMIT_READ: str = "120/minute"
    RATE_LIMIT_AUTH: str = "10/minute"

    # Sentry
    SENTRY_DSN: Optional[str] = None

    # Google Cloud
    GCP_PROJECT_ID: str = ""

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def validate_db(cls, v: str) -> str:
        if v and v.startswith("postgresql://"):
            return v.replace("postgresql://", "postgresql+asyncpg://", 1)
        return v

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache
def get_settings() -> Settings:
    env = os.getenv("APP_ENV", "development")
    if env == "production":
        _load_from_secret_manager()
    return Settings()


def _load_from_secret_manager() -> None:
    """Pull secrets from Google Secret Manager into env at startup."""
    try:
        from google.cloud import secretmanager  # type: ignore
        import json

        client = secretmanager.SecretManagerServiceClient()
        project = os.getenv("GCP_PROJECT_ID", "")
        secrets_to_load = [
            ("growth-dna-db-url", "DATABASE_URL"),
            ("growth-dna-firebase-creds", "FIREBASE_CREDENTIALS_JSON"),
            ("growth-dna-gemini-key", "GEMINI_API_KEY"),
            ("growth-dna-fernet-key", "FERNET_KEY"),
        ]
        for secret_id, env_var in secrets_to_load:
            name = f"projects/{project}/secrets/{secret_id}/versions/latest"
            try:
                response = client.access_secret_version(request={"name": name})
                os.environ[env_var] = response.payload.data.decode("UTF-8")
            except Exception:
                pass  # handled by startup health check
    except ImportError:
        pass
