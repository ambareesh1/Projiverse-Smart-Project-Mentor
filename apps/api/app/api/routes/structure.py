"""Project structure analysis endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Query

from app.api.deps import StructureServiceDep
from app.core.responses import ApiResponse, success_response
from app.schemas.structure import ProjectStructureResponse

router = APIRouter(
    prefix="/projects",
    tags=["analysis"],
    responses={404: {"description": "Project not found"}},
)


@router.get(
    "/{project_id}/structure",
    response_model=ApiResponse[ProjectStructureResponse],
    summary="Get project structure analysis",
    description=(
        "Returns a UI-friendly folder tree, important files, detected modules, and "
        "student-friendly structure explanation. Runs analysis on first request or when "
        "refresh=true."
    ),
)
def get_project_structure(
    project_id: uuid.UUID,
    service: StructureServiceDep,
    refresh: bool = Query(False, description="Re-run structure analysis"),
) -> ApiResponse[ProjectStructureResponse]:
    result = service.get_structure(project_id, refresh=refresh)
    return success_response(result, message="Project structure retrieved successfully")
