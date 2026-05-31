"""Standard API response envelopes."""

from typing import Any, Generic, TypeVar

from app.schemas.common import SchemaBase

T = TypeVar("T")


class ErrorDetail(SchemaBase):
    code: str
    message: str
    details: dict[str, Any] | None = None


class ApiResponse(SchemaBase, Generic[T]):
    success: bool = True
    data: T
    message: str = ""


class ApiErrorResponse(SchemaBase):
    success: bool = False
    error: ErrorDetail


class PaginationMeta(SchemaBase):
    page: int
    page_size: int
    total: int
    total_pages: int


class PaginatedData(SchemaBase, Generic[T]):
    items: list[T]
    pagination: PaginationMeta


def success_response(data: T, message: str = "") -> ApiResponse[T]:
    return ApiResponse(success=True, data=data, message=message)


def paginated_response(
    items: list[T],
    *,
    page: int,
    page_size: int,
    total: int,
    message: str = "",
) -> ApiResponse[PaginatedData[T]]:
    total_pages = max(1, (total + page_size - 1) // page_size) if page_size else 1
    return success_response(
        PaginatedData(
            items=items,
            pagination=PaginationMeta(
                page=page,
                page_size=page_size,
                total=total,
                total_pages=total_pages,
            ),
        ),
        message=message,
    )


def error_response(
    code: str,
    message: str,
    details: dict[str, Any] | None = None,
) -> ApiErrorResponse:
    return ApiErrorResponse(
        success=False,
        error=ErrorDetail(code=code, message=message, details=details),
    )
