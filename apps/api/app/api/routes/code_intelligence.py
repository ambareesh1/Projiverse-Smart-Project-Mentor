"""Code intelligence analysis endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Query

from app.api.deps import CodeIntelligenceServiceDep
from app.core.responses import ApiResponse, success_response
from app.schemas.code_intelligence import CodeIntelligenceResponse

router = APIRouter(
    prefix="/projects",
    tags=["analysis"],
    responses={404: {"description": "Project not found"}},
)


@router.get(
    "/{project_id}/code-intelligence",
    response_model=ApiResponse[CodeIntelligenceResponse],
    summary="Get static code intelligence",
    description=(
        "Statically analyzes source files for functions, classes, routes, models, "
        "imports, and relationships. Never executes code. Use refresh=true to re-run."
    ),
)
def get_project_code_intelligence(
    project_id: uuid.UUID,
    service: CodeIntelligenceServiceDep,
    refresh: bool = Query(False, description="Re-run code intelligence analysis"),
) -> ApiResponse[CodeIntelligenceResponse]:
    result = service.get_code_intelligence(project_id, refresh=refresh)
    return success_response(result, message="Code intelligence retrieved successfully")
