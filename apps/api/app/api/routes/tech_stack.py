"""Tech stack detection endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Query

from app.api.deps import TechStackServiceDep
from app.core.responses import ApiResponse, success_response
from app.schemas.tech_stack import TechStackResponse

router = APIRouter(
    prefix="/projects",
    tags=["analysis"],
    responses={404: {"description": "Project not found"}},
)


@router.get(
    "/{project_id}/tech-stack",
    response_model=ApiResponse[TechStackResponse],
    summary="Get detected tech stack",
    description=(
        "Returns evidence-based tech stack summary for a project. "
        "Runs detection on first request or when refresh=true."
    ),
)
def get_project_tech_stack(
    project_id: uuid.UUID,
    service: TechStackServiceDep,
    refresh: bool = Query(False, description="Re-run tech stack detection"),
) -> ApiResponse[TechStackResponse]:
    result = service.get_tech_stack(project_id, refresh=refresh)
    return success_response(result, message="Tech stack retrieved successfully")
