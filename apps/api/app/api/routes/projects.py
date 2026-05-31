"""Project Mentor AI — project CRUD and analysis output endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Query, status

from app.api.deps import PaginationDep, ProjectServiceDep
from app.core.responses import ApiResponse, PaginatedData, paginated_response, success_response
from app.models.enums import ProjectStatus
from app.schemas.project import (
    ProjectCreate,
    ProjectFileRead,
    ProjectRead,
)
from app.schemas.project_entities import ProjectModuleRead

router = APIRouter(
    prefix="/projects",
    tags=["projects"],
    responses={
        404: {"description": "Project or related resource not found"},
        422: {"description": "Validation error"},
    },
)


@router.post(
    "",
    response_model=ApiResponse[ProjectRead],
    status_code=status.HTTP_201_CREATED,
    summary="Create a project",
    description="Create a new project record. Upload and analysis are handled in later phases.",
)
def create_project(
    payload: ProjectCreate,
    service: ProjectServiceDep,
) -> ApiResponse[ProjectRead]:
    project = service.create_project(payload)
    return success_response(project, message="Project created successfully")


@router.get(
    "",
    response_model=ApiResponse[PaginatedData[ProjectRead]],
    summary="List projects",
    description="Paginated project list with optional status filter.",
)
def list_projects(
    service: ProjectServiceDep,
    pagination: PaginationDep,
    status_filter: ProjectStatus | None = Query(
        None,
        alias="status",
        description="Filter by project status",
    ),
) -> ApiResponse[PaginatedData[ProjectRead]]:
    items, total = service.list_projects(
        status=status_filter,
        skip=pagination.skip,
        limit=pagination.page_size,
    )
    return paginated_response(
        items,
        page=pagination.page,
        page_size=pagination.page_size,
        total=total,
        message="Projects retrieved successfully",
    )


@router.get(
    "/{project_id}",
    response_model=ApiResponse[ProjectRead],
    summary="Get project by ID",
)
def get_project(
    project_id: uuid.UUID,
    service: ProjectServiceDep,
) -> ApiResponse[ProjectRead]:
    project = service.get_project(project_id)
    return success_response(project, message="Project retrieved successfully")


@router.delete(
    "/{project_id}",
    response_model=ApiResponse[dict],
    summary="Delete a project",
    description="Deletes the project and all related records (cascade).",
)
def delete_project(
    project_id: uuid.UUID,
    service: ProjectServiceDep,
) -> ApiResponse[dict]:
    service.delete_project(project_id)
    return success_response({"id": str(project_id)}, message="Project deleted successfully")


@router.get(
    "/{project_id}/files",
    response_model=ApiResponse[PaginatedData[ProjectFileRead]],
    summary="List indexed project files",
)
def list_files(
    project_id: uuid.UUID,
    service: ProjectServiceDep,
    pagination: PaginationDep,
) -> ApiResponse[PaginatedData[ProjectFileRead]]:
    items, total = service.list_files(
        project_id,
        skip=pagination.skip,
        limit=pagination.page_size,
    )
    return paginated_response(
        items,
        page=pagination.page,
        page_size=pagination.page_size,
        total=total,
        message="Files retrieved successfully",
    )


@router.get(
    "/{project_id}/modules",
    response_model=ApiResponse[PaginatedData[ProjectModuleRead]],
    summary="List detected project modules",
)
def list_modules(
    project_id: uuid.UUID,
    service: ProjectServiceDep,
    pagination: PaginationDep,
) -> ApiResponse[PaginatedData[ProjectModuleRead]]:
    items, total = service.list_modules(
        project_id,
        skip=pagination.skip,
        limit=pagination.page_size,
    )
    return paginated_response(
        items,
        page=pagination.page,
        page_size=pagination.page_size,
        total=total,
        message="Modules retrieved successfully",
    )
