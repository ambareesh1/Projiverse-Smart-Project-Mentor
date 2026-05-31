"""Project upload endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, File, UploadFile, status

from app.api.deps import GitHubIngestionServiceDep, UploadServiceDep
from app.core.responses import ApiResponse, success_response
from app.schemas.project import GitHubImportRequest, GitHubImportResponse, ZipUploadResponse

router = APIRouter(
    prefix="/projects",
    tags=["uploads"],
    responses={
        400: {"description": "Invalid upload or corrupted ZIP"},
        404: {"description": "Project not found"},
        409: {"description": "Project cannot accept uploads"},
    },
)


@router.post(
    "/{project_id}/upload/zip",
    response_model=ApiResponse[ZipUploadResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Upload project ZIP archive",
    description=(
        "Accepts a multipart ZIP file, stores it safely, extracts source files with "
        "zip-slip protection, indexes text files, and queues analysis."
    ),
)
async def upload_project_zip(
    project_id: uuid.UUID,
    service: UploadServiceDep,
    file: UploadFile = File(..., description="ZIP archive containing project source code"),
) -> ApiResponse[ZipUploadResponse]:
    result = await service.upload_zip(project_id, file)
    data = ZipUploadResponse(
        project_id=result.project_id,
        upload_id=result.upload_id,
        total_files_detected=result.total_files_detected,
        ignored_files_count=result.ignored_files_count,
        scan_status=result.scan_status,
        secrets_detected_count=result.secrets_detected_count,
        secrets_redacted_count=result.secrets_redacted_count,
        dangerous_files_count=result.dangerous_files_count,
        next_step=result.next_step,
    )
    return success_response(data, message="ZIP uploaded and extracted successfully")


@router.post(
    "/{project_id}/upload/github",
    response_model=ApiResponse[GitHubImportResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Import project from GitHub",
    description=(
        "Downloads a public GitHub repository archive (default branch), applies the same "
        "safe extraction and ignore rules as ZIP upload, indexes files, and queues analysis."
    ),
)
async def import_project_github(
    project_id: uuid.UUID,
    payload: GitHubImportRequest,
    service: GitHubIngestionServiceDep,
) -> ApiResponse[GitHubImportResponse]:
    result = await service.import_from_github(project_id, payload.repo_url)
    data = GitHubImportResponse(
        project_id=result.project_id,
        upload_id=result.upload_id,
        total_files_detected=result.total_files_detected,
        ignored_files_count=result.ignored_files_count,
        scan_status=result.scan_status,
        secrets_detected_count=result.secrets_detected_count,
        secrets_redacted_count=result.secrets_redacted_count,
        dangerous_files_count=result.dangerous_files_count,
        next_step=result.next_step,
    )
    return success_response(data, message="GitHub repository imported successfully")
