"""Project processing pipeline endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, BackgroundTasks, Query, status

from app.api.deps import PipelineServiceDep
from app.core.responses import ApiResponse, success_response
from app.schemas.pipeline import ProcessProjectResponse, RetryJobResponse
from app.schemas.project import ProjectStatusRead

router = APIRouter(
    prefix="/projects",
    tags=["processing"],
    responses={404: {"description": "Project not found"}},
)


@router.post(
    "/{project_id}/process",
    response_model=ApiResponse[ProcessProjectResponse],
    status_code=status.HTTP_202_ACCEPTED,
    summary="Start full project processing pipeline",
    description=(
        "Runs upload validation, tech stack detection, structure analysis, code intelligence, "
        "chunking, explanations, diagrams, and glossary generation. Returns immediately while "
        "processing continues in the background."
    ),
)
def start_project_processing(
    project_id: uuid.UUID,
    service: PipelineServiceDep,
    background_tasks: BackgroundTasks,
    force: bool = Query(False, description="Re-run processing even if already completed"),
) -> ApiResponse[ProcessProjectResponse]:
    result = service.start_processing(
        project_id,
        force=force,
        background_tasks=background_tasks,
    )
    return success_response(result, message=result.message)


@router.get(
    "/{project_id}/status",
    response_model=ApiResponse[ProjectStatusRead],
    summary="Get project processing status",
    description="Returns project status and the latest processing job progress.",
)
def get_project_processing_status(
    project_id: uuid.UUID,
    service: PipelineServiceDep,
) -> ApiResponse[ProjectStatusRead]:
    result = service.get_status(project_id)
    return success_response(result, message="Project status retrieved successfully")


@router.post(
    "/{project_id}/jobs/{job_id}/retry",
    response_model=ApiResponse[RetryJobResponse],
    status_code=status.HTTP_202_ACCEPTED,
    summary="Retry a failed processing job",
    description=(
        "Re-queues a failed processing job up to PROCESSING_MAX_RETRIES times. "
        "Returns immediately while processing continues in the background."
    ),
)
def retry_failed_processing_job(
    project_id: uuid.UUID,
    job_id: uuid.UUID,
    service: PipelineServiceDep,
    background_tasks: BackgroundTasks,
) -> ApiResponse[RetryJobResponse]:
    result = service.retry_failed_job(
        project_id,
        job_id,
        background_tasks=background_tasks,
    )
    return success_response(result, message=result.message)
