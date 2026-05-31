"""Startup configuration validation."""

from __future__ import annotations

from dataclasses import dataclass, field

from app.core.config import Settings


@dataclass
class ConfigValidationResult:
    ok: bool
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


def validate_settings(settings: Settings) -> ConfigValidationResult:
    result = ConfigValidationResult(ok=True)

    if settings.app_env.lower() == "production":
        if settings.debug:
            result.errors.append("DEBUG must be false in production.")
        if not settings.database_url:
            result.errors.append("DATABASE_URL is required in production.")
        if not settings.openrouter_api_key and not settings.ai_mock_mode:
            result.errors.append(
                "OPENROUTER_API_KEY or AI_MOCK_MODE=true is required in production.",
            )
        if not settings.admin_api_key:
            result.errors.append("ADMIN_API_KEY is required in production.")

    if settings.max_upload_size_mb <= 0:
        result.errors.append("MAX_UPLOAD_SIZE_MB must be greater than zero.")

    if settings.default_page_size > settings.max_page_size:
        result.errors.append("DEFAULT_PAGE_SIZE cannot exceed MAX_PAGE_SIZE.")

    if settings.llm_max_retries < 0:
        result.errors.append("LLM_MAX_RETRIES cannot be negative.")

    if settings.processing_max_retries < 0:
        result.errors.append("PROCESSING_MAX_RETRIES cannot be negative.")

    if settings.max_extracted_file_count <= 0:
        result.errors.append("MAX_EXTRACTED_FILE_COUNT must be greater than zero.")

    if settings.max_extracted_total_bytes <= 0:
        result.errors.append("MAX_EXTRACTED_TOTAL_BYTES must be greater than zero.")

    if settings.max_zip_compression_ratio <= 1:
        result.errors.append("MAX_ZIP_COMPRESSION_RATIO must be greater than 1.")

    if result.errors:
        result.ok = False
    return result
