"""Rate limiting middleware placeholder — wire Redis-backed limiter in production."""

import structlog
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from app.core.config import settings
from app.core.responses import error_response

logger = structlog.get_logger(__name__)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Placeholder rate-limit hook.
    Currently passes all requests; replace _is_rate_limited with Redis token bucket.
    """

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        if settings.rate_limit_enabled and await self._is_rate_limited(request):
            body = error_response(
                code="RATE_LIMIT_EXCEEDED",
                message="Too many requests. Please try again later.",
            )
            from fastapi.responses import JSONResponse

            return JSONResponse(status_code=429, content=body.model_dump())

        return await call_next(request)

    async def _is_rate_limited(self, request: Request) -> bool:  # noqa: ARG002
        # TODO: implement Redis sliding window using settings.rate_limit_per_minute
        return False
