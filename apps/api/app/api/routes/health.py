"""Health and readiness endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.core.config import settings
from app.core.health import check_ai_provider, check_database, check_redis
from app.core.responses import ApiResponse, error_response, success_response

router = APIRouter(tags=["health"])


def _health_response(check: dict, *, message: str) -> JSONResponse | ApiResponse[dict]:
    status = check.get("status", "error")
    if status == "ok" or status == "degraded":
        return success_response(check, message=message)
    body = error_response(
        code="HEALTH_CHECK_FAILED",
        message=check.get("message", "Dependency check failed"),
        details={k: v for k, v in check.items() if k not in {"status", "message"}},
    )
    return JSONResponse(status_code=503, content=body.model_dump())


@router.get(
    "/health",
    response_model=ApiResponse[dict],
    summary="API v1 health check",
    description="Returns service liveness for the versioned API.",
)
async def api_health() -> ApiResponse[dict]:
    return success_response(
        {"status": "ok", "version": "v1", "environment": settings.app_env},
        message="API is healthy",
    )


@router.get(
    "/health/db",
    summary="Database health check",
    description="Verifies PostgreSQL connectivity.",
)
async def api_health_db(db: Session = Depends(get_db)):
    return _health_response(check_database(db), message="Database health check completed")


@router.get(
    "/health/redis",
    summary="Redis health check",
    description="Verifies Redis connectivity.",
)
async def api_health_redis():
    return _health_response(check_redis(), message="Redis health check completed")


@router.get(
    "/health/ai",
    summary="AI provider health check",
    description="Verifies LLM provider reachability or mock mode.",
)
async def api_health_ai():
    return _health_response(check_ai_provider(), message="AI provider health check completed")
