"""Application settings loaded from environment variables."""

from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "Projiverse Project Mentor API"
    app_env: str = "development"
    debug: bool = True
    api_v1_prefix: str = "/api/v1"

    host: str = "0.0.0.0"
    port: int = 8000

    cors_origins: list[str] = Field(default=["http://localhost:3000"])
    request_id_header: str = "X-Request-ID"

    database_url: str = "postgresql+psycopg://projiverse:projiverse_dev@localhost:5432/projiverse"
    redis_url: str = "redis://localhost:6379/0"

    max_upload_size_mb: int = 100
    storage_root: str = "./storage"
    max_extracted_file_bytes: int = 5 * 1024 * 1024  # 5 MB per indexed file
    max_extracted_file_count: int = 10_000
    max_extracted_total_bytes: int = 500 * 1024 * 1024  # 500 MB total uncompressed
    max_zip_compression_ratio: float = 200.0

    max_chunk_chars: int = 4000
    min_chunk_chars: int = 80
    overlap_lines: int = 3
    max_file_size_for_chunking: int = 5 * 1024 * 1024  # 5 MB per chunkable file

    github_import_timeout_seconds: float = 120.0
    max_github_repo_size_mb: int = 100
    github_token: str | None = None
    github_user_agent: str = "Projiverse-Project-Mentor/0.1"

    rate_limit_enabled: bool = False
    rate_limit_per_minute: int = 60

    default_page_size: int = 20
    max_page_size: int = 100

    openrouter_api_key: str | None = None
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    openrouter_http_referer: str = "http://localhost:8000"
    cheap_model: str = "google/gemini-2.0-flash-lite-001"
    standard_model: str = "anthropic/claude-3.5-sonnet"
    strong_model: str = "anthropic/claude-3-opus"
    ai_mock_mode: bool = False
    llm_timeout_seconds: float = 60.0
    llm_max_retries: int = 3
    llm_retry_base_delay_seconds: float = 1.0

    api_public_base_url: str = "http://localhost:8000"

    elevenlabs_api_key: str | None = None
    elevenlabs_default_voice_id: str | None = None
    elevenlabs_timeout_seconds: float = 60.0
    voice_mock_mode: bool = False
    voice_max_script_words: int = 350

    admin_api_key: str | None = None

    processing_max_retries: int = 2

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    @property
    def max_github_repo_bytes(self) -> int:
        return self.max_github_repo_size_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
