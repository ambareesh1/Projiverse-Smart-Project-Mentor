"""Code chunk endpoints for RAG preparation."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Query

from app.api.deps import CodeChunkingServiceDep
from app.core.responses import ApiResponse, success_response
from app.schemas.chunks import CodeChunksResponse

router = APIRouter(
    prefix="/projects",
    tags=["analysis"],
    responses={404: {"description": "Project not found"}},
)


@router.get(
    "/{project_id}/chunks",
    response_model=ApiResponse[CodeChunksResponse],
    summary="Get code chunks for RAG",
    description=(
        "Prepares and returns code chunks split at logical boundaries "
        "(functions, classes, components, routes, models). "
        "Use refresh=true to re-chunk from extracted source files."
    ),
)
def get_project_chunks(
    project_id: uuid.UUID,
    service: CodeChunkingServiceDep,
    refresh: bool = Query(False, description="Re-run chunking from source files"),
) -> ApiResponse[CodeChunksResponse]:
    result = service.get_chunks(project_id, refresh=refresh)
    return success_response(result, message="Code chunks retrieved successfully")
