"""Request ID middleware — binds X-Request-ID and route context to structlog."""

import uuid

import structlog
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from app.core.config import settings
from app.core.log_context import bind_request_context, clear_log_context


class RequestIDMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        request_id = request.headers.get(settings.request_id_header) or str(uuid.uuid4())
        clear_log_context()
        structlog.contextvars.bind_contextvars(request_id=request_id)
        bind_request_context(request_id=request_id, path=str(request.url.path))

        response = await call_next(request)
        response.headers[settings.request_id_header] = request_id
        return response
