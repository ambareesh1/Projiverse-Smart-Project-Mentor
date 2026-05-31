"""Project explanation generation endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, status

from app.api.deps import ExplanationGeneratorServiceDep, PaginationDep
from app.core.responses import ApiResponse, PaginatedData, paginated_response, success_response
from app.schemas.explanations import GenerateExplanationsResponse
from app.schemas.project import ProjectExplanationRead

router = APIRouter(
    prefix="/projects",
    tags=["explanations"],
    responses={404: {"description": "Project not found"}},
)


@router.post(
    "/{project_id}/generate-explanations",
    response_model=ApiResponse[GenerateExplanationsResponse],
    status_code=status.HTTP_202_ACCEPTED,
    summary="Generate project explanations",
    description=(
        "Runs the explanation generator synchronously for now. Creates an EXPLANATION "
        "processing job and stores overview, basics, architecture, and other sections "
        "in project_explanations."
    ),
)
def generate_project_explanations(
    project_id: uuid.UUID,
    service: ExplanationGeneratorServiceDep,
) -> ApiResponse[GenerateExplanationsResponse]:
    result = service.generate_explanations(project_id)
    return success_response(result, message="Project explanations generated successfully")


@router.get(
    "/{project_id}/explanations",
    response_model=ApiResponse[PaginatedData[ProjectExplanationRead]],
    summary="List project explanations",
)
def list_project_explanations(
    project_id: uuid.UUID,
    service: ExplanationGeneratorServiceDep,
    pagination: PaginationDep,
) -> ApiResponse[PaginatedData[ProjectExplanationRead]]:
    items, total = service.list_explanations(
        project_id,
        skip=pagination.skip,
        limit=pagination.page_size,
    )
    return paginated_response(
        items,
        page=pagination.page,
        page_size=pagination.page_size,
        total=total,
        message="Explanations retrieved successfully",
    )
