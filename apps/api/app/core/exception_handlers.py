"""Global exception handlers — user-safe responses, detailed internal logs."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.config import settings
from app.core.exceptions import AppError
from app.core.logging import get_logger
from app.core.responses import error_response

logger = get_logger(__name__)


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
        logger.warning(
            "app_error",
            code=exc.code,
            public_message=exc.public_message,
            internal_message=exc.internal_message,
            path=request.url.path,
            status_code=exc.status_code,
        )
        body = error_response(
            code=exc.code,
            message=exc.public_message,
            details=exc.details,
        )
        return JSONResponse(status_code=exc.status_code, content=body.model_dump())

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(
        request: Request,
        exc: StarletteHTTPException,
    ) -> JSONResponse:
        logger.warning(
            "http_exception",
            path=request.url.path,
            status_code=exc.status_code,
            detail=str(exc.detail),
        )
        code = f"HTTP_{exc.status_code}"
        message = str(exc.detail) if exc.status_code < 500 else "Request could not be completed."
        body = error_response(code=code, message=message)
        return JSONResponse(status_code=exc.status_code, content=body.model_dump())

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        logger.warning(
            "validation_error",
            path=request.url.path,
            errors=exc.errors(),
        )
        body = error_response(
            code="VALIDATION_ERROR",
            message="Request validation failed",
            details={"errors": exc.errors()},
        )
        return JSONResponse(status_code=422, content=body.model_dump())

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.exception(
            "unhandled_error",
            path=request.url.path,
            error_type=type(exc).__name__,
            error=str(exc),
        )
        message = (
            str(exc)
            if settings.debug
            and settings.app_env.lower() != "production"
            and not _looks_sensitive(str(exc))
            else "An unexpected error occurred. Please try again."
        )
        body = error_response(code="INTERNAL_ERROR", message=message)
        return JSONResponse(status_code=500, content=body.model_dump())


def _looks_sensitive(value: str) -> bool:
    lower = value.lower()
    markers = ("password", "secret", "token", "api_key", "traceback", "sqlalchemy")
    return any(marker in lower for marker in markers)
