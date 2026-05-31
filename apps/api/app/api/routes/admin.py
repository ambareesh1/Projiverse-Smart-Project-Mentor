"""Admin review endpoints for Projiverse team."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Header, Query, status

from app.api.deps import AdminReviewServiceDep, PaginationDep
from app.core.config import settings
from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.responses import ApiResponse, PaginatedData, paginated_response, success_response
from app.models.enums import ProjectStatus, ReviewStatus
from app.schemas.admin import (
    AdminExplanationEditRequest,
    AdminExplanationRead,
    AdminHideGlossaryTermResponse,
    AdminProjectListItem,
    AdminProjectReviewDetail,
    AdminRegenerateSectionResponse,
    AdminReviewActionResponse,
    AdminSectionReviewResponse,
)

router = APIRouter(
    prefix="/admin/projects",
    tags=["admin"],
    responses={
        401: {"description": "Admin access required"},
        404: {"description": "Resource not found"},
    },
)


def require_admin(x_admin_key: str | None = Header(default=None, alias="X-Admin-Key")) -> None:
    if settings.app_env.lower() == "production" and not settings.admin_api_key:
        raise ForbiddenError(
            "Admin API is not configured.",
            code="ADMIN_NOT_CONFIGURED",
            user_message="Admin access is disabled.",
        )
    if not settings.admin_api_key:
        return
    if x_admin_key != settings.admin_api_key:
        raise UnauthorizedError(
            "Admin access denied.",
            code="ADMIN_ACCESS_DENIED",
            user_message="Admin access denied.",
        )


@router.get(
    "",
    response_model=ApiResponse[PaginatedData[AdminProjectListItem]],
    dependencies=[Depends(require_admin)],
    summary="List projects for admin review",
)
def list_admin_projects(
    service: AdminReviewServiceDep,
    pagination: PaginationDep,
    status_filter: ProjectStatus | None = Query(None, alias="status"),
    review_status: ReviewStatus | None = Query(None, alias="review_status"),
    tech_stack: str | None = Query(None, description="Filter by tech stack keyword"),
) -> ApiResponse[PaginatedData[AdminProjectListItem]]:
    items, total = service.list_projects(
        status=status_filter,
        review_status=review_status,
        tech_stack_query=tech_stack,
        skip=pagination.skip,
        limit=pagination.page_size,
    )
    return paginated_response(
        items,
        page=pagination.page,
        page_size=pagination.page_size,
        total=total,
        message="Admin projects retrieved successfully",
    )


@router.get(
    "/{project_id}/review",
    response_model=ApiResponse[AdminProjectReviewDetail],
    dependencies=[Depends(require_admin)],
    summary="Get full project review payload",
)
def get_project_review(
    project_id: uuid.UUID,
    service: AdminReviewServiceDep,
) -> ApiResponse[AdminProjectReviewDetail]:
    detail = service.get_review_detail(project_id)
    return success_response(detail, message="Project review detail retrieved")


@router.post(
    "/{project_id}/approve",
    response_model=ApiResponse[AdminReviewActionResponse],
    dependencies=[Depends(require_admin)],
    summary="Approve project for publishing",
)
def approve_project(
    project_id: uuid.UUID,
    service: AdminReviewServiceDep,
) -> ApiResponse[AdminReviewActionResponse]:
    result = service.approve_project(project_id)
    return success_response(result, message=result.message)


@router.post(
    "/{project_id}/needs-changes",
    response_model=ApiResponse[AdminReviewActionResponse],
    dependencies=[Depends(require_admin)],
    summary="Mark project as needs changes",
)
def mark_project_needs_changes(
    project_id: uuid.UUID,
    service: AdminReviewServiceDep,
) -> ApiResponse[AdminReviewActionResponse]:
    result = service.mark_project_needs_changes(project_id)
    return success_response(result, message=result.message)


@router.post(
    "/{project_id}/explanations/{explanation_id}/approve",
    response_model=ApiResponse[AdminSectionReviewResponse],
    dependencies=[Depends(require_admin)],
    summary="Approve a single explanation section",
)
def approve_explanation(
    project_id: uuid.UUID,
    explanation_id: uuid.UUID,
    service: AdminReviewServiceDep,
) -> ApiResponse[AdminSectionReviewResponse]:
    result = service.approve_explanation(project_id, explanation_id)
    return success_response(result, message=result.message)


@router.post(
    "/{project_id}/explanations/{explanation_id}/needs-changes",
    response_model=ApiResponse[AdminSectionReviewResponse],
    dependencies=[Depends(require_admin)],
    summary="Mark explanation section as needs review",
)
def mark_explanation_needs_changes(
    project_id: uuid.UUID,
    explanation_id: uuid.UUID,
    service: AdminReviewServiceDep,
) -> ApiResponse[AdminSectionReviewResponse]:
    result = service.mark_explanation_needs_changes(project_id, explanation_id)
    return success_response(result, message=result.message)


@router.patch(
    "/{project_id}/explanations/{explanation_id}",
    response_model=ApiResponse[AdminExplanationRead],
    dependencies=[Depends(require_admin)],
    summary="Manually edit an explanation section",
)
def edit_explanation(
    project_id: uuid.UUID,
    explanation_id: uuid.UUID,
    payload: AdminExplanationEditRequest,
    service: AdminReviewServiceDep,
) -> ApiResponse[AdminExplanationRead]:
    result = service.edit_explanation(project_id, explanation_id, payload)
    return success_response(result, message="Explanation updated")


@router.post(
    "/{project_id}/explanations/{explanation_id}/regenerate",
    response_model=ApiResponse[AdminRegenerateSectionResponse],
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(require_admin)],
    summary="Regenerate a single explanation section",
)
def regenerate_explanation(
    project_id: uuid.UUID,
    explanation_id: uuid.UUID,
    service: AdminReviewServiceDep,
) -> ApiResponse[AdminRegenerateSectionResponse]:
    result = service.regenerate_section(project_id, explanation_id)
    return success_response(result, message=result.message)


@router.post(
    "/{project_id}/glossary/{term_id}/hide",
    response_model=ApiResponse[AdminHideGlossaryTermResponse],
    dependencies=[Depends(require_admin)],
    summary="Hide an incorrect glossary term from students",
)
def hide_glossary_term(
    project_id: uuid.UUID,
    term_id: uuid.UUID,
    service: AdminReviewServiceDep,
) -> ApiResponse[AdminHideGlossaryTermResponse]:
    result = service.hide_glossary_term(project_id, term_id)
    return success_response(result, message=result.message)
