"""Application entrypoint — mounts routers, middleware, and lifecycle hooks."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.api.router import api_router
from app.core.config import settings
from app.core.config_validation import validate_settings
from app.core.exception_handlers import register_exception_handlers
from app.core.health import check_ai_provider, check_database, check_redis
from app.core.logging import configure_logging, get_logger
from app.core.middleware import RateLimitMiddleware, RequestIDMiddleware, RequestTimingMiddleware
from app.core.responses import ApiResponse, error_response, success_response

configure_logging()
logger = get_logger(__name__)


def _dependency_health_response(check: dict, *, message: str) -> JSONResponse | ApiResponse[dict]:
    status = check.get("status", "error")
    if status in {"ok", "degraded"}:
        return success_response(check, message=message)
    body = error_response(
        code="HEALTH_CHECK_FAILED",
        message=check.get("message", "Dependency check failed"),
        details={k: v for k, v in check.items() if k not in {"status", "message"}},
    )
    return JSONResponse(status_code=503, content=body.model_dump())


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup/shutdown hooks — config validation, DB pools, Redis."""
    validation = validate_settings(settings)
    for warning in validation.warnings:
        logger.warning("config_validation_warning", message=warning)
    if not validation.ok:
        for error in validation.errors:
            logger.error("config_validation_error", message=error)
        if settings.app_env.lower() == "production":
            raise RuntimeError(
                f"Invalid configuration: {'; '.join(validation.errors)}",
            )
    logger.info("starting_api", app_name=settings.app_name, env=settings.app_env)
    yield
    logger.info("shutting_down_api")


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description=(
            "Projiverse Project Mentor AI — analyze academic projects and generate "
            "beginner-friendly explanations, architecture diagrams, and glossary terms."
        ),
        docs_url="/docs" if settings.debug else None,
        redoc_url="/redoc" if settings.debug else None,
        lifespan=lifespan,
        openapi_tags=[
            {
                "name": "health",
                "description": "Service liveness and readiness checks",
            },
            {
                "name": "projects",
                "description": "Project CRUD and analysis output retrieval",
            },
            {
                "name": "uploads",
                "description": "ZIP upload, extraction, and ingestion",
            },
            {
                "name": "analysis",
                "description": "Tech stack detection and static project analysis",
            },
        ],
    )

    register_exception_handlers(app)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=[settings.request_id_header, "X-Response-Time-Ms"],
    )
    app.add_middleware(RateLimitMiddleware)
    app.add_middleware(RequestTimingMiddleware)
    app.add_middleware(RequestIDMiddleware)

    app.include_router(api_router, prefix=settings.api_v1_prefix)

    media_root = Path(settings.storage_root).resolve()
    audio_dir = media_root / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)
    app.mount(
        f"{settings.api_v1_prefix}/media",
        StaticFiles(directory=str(audio_dir)),
        name="media",
    )

    @app.get(
        "/health",
        tags=["health"],
        response_model=ApiResponse[dict],
        summary="Root health check",
    )
    async def health_check() -> ApiResponse[dict]:
        return success_response(
            {"status": "ok", "service": "projiverse-api", "environment": settings.app_env},
            message="Service is healthy",
        )

    @app.get("/health/db", tags=["health"], summary="Root database health check")
    async def health_db(db: Session = Depends(get_db)):
        return _dependency_health_response(
            check_database(db),
            message="Database health check completed",
        )

    @app.get("/health/redis", tags=["health"], summary="Root Redis health check")
    async def health_redis():
        return _dependency_health_response(check_redis(), message="Redis health check completed")

    @app.get("/health/ai", tags=["health"], summary="Root AI provider health check")
    async def health_ai():
        return _dependency_health_response(
            check_ai_provider(),
            message="AI provider health check completed",
        )

    return app


app = create_app()
