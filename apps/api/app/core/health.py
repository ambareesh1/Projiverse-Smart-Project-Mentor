"""Health check helpers for dependency readiness probes."""

from __future__ import annotations

import httpx
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings


def check_database(db: Session) -> dict:
    try:
        db.execute(text("SELECT 1"))
        return {"status": "ok"}
    except Exception as exc:
        return {"status": "error", "message": "Database connection failed", "detail": type(exc).__name__}


def check_redis() -> dict:
    try:
        import redis

        client = redis.from_url(settings.redis_url, socket_connect_timeout=2)
        client.ping()
        return {"status": "ok"}
    except Exception as exc:
        return {"status": "error", "message": "Redis connection failed", "detail": type(exc).__name__}


def check_ai_provider() -> dict:
    if settings.ai_mock_mode:
        return {"status": "ok", "mode": "mock"}

    if not settings.openrouter_api_key:
        return {"status": "degraded", "message": "AI provider not configured"}

    try:
        with httpx.Client(timeout=5.0) as client:
            response = client.get(
                f"{settings.openrouter_base_url.rstrip('/')}/models",
                headers={"Authorization": f"Bearer {settings.openrouter_api_key}"},
            )
            if response.status_code < 500:
                return {"status": "ok", "provider": "openrouter"}
            return {
                "status": "degraded",
                "message": "AI provider returned an error",
                "http_status": response.status_code,
            }
    except Exception as exc:
        return {
            "status": "error",
            "message": "AI provider health check failed",
            "detail": type(exc).__name__,
        }
