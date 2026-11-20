from functools import lru_cache

from google import genai
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Google Cloud / Vertex AI
    gcp_project_id: str = ""
    gcp_location: str = "asia-south1"
    gcp_embedding_location: str = "global"

    # Models
    voice_model: str = "gemini-3.8-live"
    flash_lite_model: str = "gemini-3.5-flash-lite"
    embedding_model: str = "gemini-embedding-2"
    embedding_dimensions: int = 768

    # Database (Cloud SQL PostgreSQL 16 + pgvector)
    database_url: str = "postgresql+asyncpg://postgres:password@127.0.0.1:5432/sahayak"

    # Cloud Storage (asia-south1)
    gcs_bucket_name: str = ""

    # Twilio
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_phone_number: str = ""

    # Server
    public_base_url: str = "http://localhost:8080"
    log_level: str = "INFO"
    port: int = 8080


@lru_cache
def get_settings() -> Settings:
    return Settings()


@lru_cache
def get_vertex_client() -> genai.Client:
    """Regional Vertex AI client pinned to asia-south1 for Voice Core & Flash-Lite."""
    settings = get_settings()
    return genai.Client(
        vertexai=True,
        project=settings.gcp_project_id,
        location=settings.gcp_location,
    )


@lru_cache
def get_embedding_client() -> genai.Client:
    """Global Vertex AI client required for gemini-embedding-2."""
    settings = get_settings()
    return genai.Client(
        vertexai=True,
        project=settings.gcp_project_id,
        location=settings.gcp_embedding_location,
    )
