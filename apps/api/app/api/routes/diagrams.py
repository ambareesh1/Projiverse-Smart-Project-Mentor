"""Project diagram endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Query

from app.api.deps import DiagramGeneratorServiceDep
from app.core.responses import ApiResponse, success_response
from app.schemas.diagrams import DiagramsResponse

router = APIRouter(
    prefix="/projects",
    tags=["diagrams"],
    responses={404: {"description": "Project not found"}},
)


@router.get(
    "/{project_id}/diagrams",
    response_model=ApiResponse[DiagramsResponse],
    summary="Get project Mermaid diagrams",
    description=(
        "Returns validated Mermaid diagrams for architecture, request flow, modules, "
        "database, and API flow. Use refresh=true to regenerate from analysis data."
    ),
)
def get_project_diagrams(
    project_id: uuid.UUID,
    service: DiagramGeneratorServiceDep,
    refresh: bool = Query(False, description="Regenerate diagrams from analysis data"),
) -> ApiResponse[DiagramsResponse]:
    result = service.get_diagrams(project_id, refresh=refresh)
    return success_response(result, message="Project diagrams retrieved successfully")
