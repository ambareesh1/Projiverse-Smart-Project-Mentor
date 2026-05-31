"""Processing pipeline service and API tests."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_pipeline_service
from app.core.exceptions import PipelineValidationError
from app.main import app
from app.models.enums import JobStatus, JobType, ProjectStatus, ReviewStatus
from app.schemas.pipeline import ProcessProjectResponse
from app.schemas.project import ProjectProcessingJobRead, ProjectStatusRead
from app.services.project_processing_pipeline_service import (
    ProjectProcessingPipelineService,
    _safe_error_message,
)

PROJECT_ID = uuid.UUID("22222222-2222-4222-8222-222222222222")
JOB_ID = uuid.UUID("55555555-5555-4555-8555-555555555555")
NOW = datetime.now(UTC)


def _sample_job(
    *,
    status: JobStatus = JobStatus.QUEUED,
    current_step: str = "queued",
    progress: int = 0,
) -> MagicMock:
    job = MagicMock()
    job.id = JOB_ID
    job.project_id = PROJECT_ID
    job.job_type = JobType.FULL_PIPELINE
    job.status = status
    job.current_step = current_step
    job.progress_percentage = progress
    job.error_message = None
    job.failure_code = None
    job.retry_count = 0
    job.started_at = None
    job.completed_at = None
    job.created_at = NOW
    job.updated_at = NOW
    return job


def _sample_project(*, status: ProjectStatus = ProjectStatus.DRAFT) -> MagicMock:
    project = MagicMock()
    project.id = PROJECT_ID
    project.status = status
    return project


def _build_service() -> tuple[ProjectProcessingPipelineService, MagicMock]:
    db = MagicMock()
    tech_stack = MagicMock()
    structure = MagicMock()
    code_intelligence = MagicMock()
    chunking = MagicMock()
    explanations = MagicMock()
    diagrams = MagicMock()
    glossary = MagicMock()

    service = ProjectProcessingPipelineService(
        db,
        tech_stack=tech_stack,
        structure=structure,
        code_intelligence=code_intelligence,
        chunking=chunking,
        explanations=explanations,
        diagrams=diagrams,
        glossary=glossary,
    )
    service.projects = MagicMock()
    service.uploads = MagicMock()
    service.files = MagicMock()
    service.jobs = MagicMock()
    return service, db


def test_safe_error_message_hides_internal_errors():
    assert _safe_error_message(RuntimeError("secret stack detail")) == (
        "Project processing failed. Please try again."
    )
    err = PipelineValidationError("No uploads found.")
    assert _safe_error_message(err) == err.public_message


def test_start_processing_returns_active_job():
    service, _ = _build_service()
    active = _sample_job(status=JobStatus.RUNNING, current_step="tech_stack_detected", progress=25)
    service.projects.get_by_id.return_value = _sample_project()
    service.jobs.get_active_job.return_value = active

    result = service.start_processing(PROJECT_ID, run_inline=False)

    assert result.already_running is True
    assert result.job_id == str(JOB_ID)
    assert result.progress_percentage == 25
    service.jobs.create_job.assert_not_called()


def test_start_processing_skips_completed_without_force():
    service, _ = _build_service()
    project = _sample_project(status=ProjectStatus.COMPLETED)
    latest = _sample_job(status=JobStatus.COMPLETED, current_step="completed", progress=100)
    service.projects.get_by_id.return_value = project
    service.jobs.get_active_job.return_value = None
    service.jobs.get_latest_by_project.return_value = latest

    result = service.start_processing(PROJECT_ID)

    assert "already processed" in result.message.lower()
    service.jobs.create_job.assert_not_called()


def test_start_processing_creates_job_and_runs_inline():
    service, db = _build_service()
    project = _sample_project(status=ProjectStatus.DRAFT)
    job = _sample_job()
    service.projects.get_by_id.return_value = project
    service.jobs.get_active_job.return_value = None
    service.jobs.create_job.return_value = job
    service.jobs.get_by_id.return_value = job
    service.uploads.list_by_project.return_value = [MagicMock()]
    service.files.list_all_by_project.return_value = [MagicMock()]

    with patch.object(service, "execute_pipeline") as execute:
        result = service.start_processing(PROJECT_ID, run_inline=True)

    service.jobs.create_job.assert_called_once()
    execute.assert_called_once_with(PROJECT_ID, JOB_ID)
    assert result.message == "Project processing completed"
    db.commit.assert_called()


def test_execute_pipeline_runs_all_steps():
    service, db = _build_service()
    project = _sample_project()
    job = _sample_job()
    service.projects.get_by_id.return_value = project
    service.jobs.get_by_id.return_value = job
    service.uploads.list_by_project.return_value = [MagicMock()]
    service.files.list_all_by_project.return_value = [MagicMock()]

    service.execute_pipeline(PROJECT_ID, JOB_ID)

    service.tech_stack.detect_and_persist.assert_called_once_with(PROJECT_ID)
    service.structure.analyze_and_persist.assert_called_once_with(PROJECT_ID)
    service.code_intelligence.analyze_and_persist.assert_called_once_with(PROJECT_ID)
    service.chunking.chunk_and_persist.assert_called_once_with(PROJECT_ID)
    service.explanations.run_generation.assert_called_once_with(PROJECT_ID, job)
    service.diagrams.generate_and_persist.assert_called_once_with(PROJECT_ID)
    service.glossary.generate_and_persist.assert_called_once_with(PROJECT_ID)
    service.projects.update_project.assert_called_with(
        project,
        status=ProjectStatus.COMPLETED,
        review_status=ReviewStatus.PENDING,
    )
    assert db.commit.call_count >= 1


def test_execute_pipeline_fails_on_missing_upload():
    service, db = _build_service()
    project = _sample_project()
    job = _sample_job()
    service.projects.get_by_id.return_value = project
    service.jobs.get_by_id.return_value = job
    service.uploads.list_by_project.return_value = []

    with patch.object(service, "_mark_failed") as mark_failed:
        service.execute_pipeline(PROJECT_ID, JOB_ID)

    db.rollback.assert_called_once()
    mark_failed.assert_called_once()
    exc = mark_failed.call_args[0][2]
    assert isinstance(exc, PipelineValidationError)


def test_execute_pipeline_marks_failed_on_step_error():
    service, db = _build_service()
    project = _sample_project()
    job = _sample_job()
    service.projects.get_by_id.return_value = project
    service.jobs.get_by_id.return_value = job
    service.uploads.list_by_project.return_value = [MagicMock()]
    service.files.list_all_by_project.return_value = [MagicMock()]
    service.tech_stack.detect_and_persist.side_effect = RuntimeError("db exploded")

    with patch.object(service, "_mark_failed") as mark_failed:
        service.execute_pipeline(PROJECT_ID, JOB_ID)

    db.rollback.assert_called_once()
    mark_failed.assert_called_once()


def test_get_status_returns_project_and_job():
    service, _ = _build_service()
    project = _sample_project(status=ProjectStatus.PROCESSING)
    job = _sample_job(status=JobStatus.RUNNING, current_step="chunks_created", progress=65)
    service.projects.get_by_id.return_value = project
    service.jobs.get_latest_by_project.return_value = job

    result = service.get_status(PROJECT_ID)

    assert isinstance(result, ProjectStatusRead)
    assert result.project_id == PROJECT_ID
    assert result.status == ProjectStatus.PROCESSING
    assert result.latest_job is not None
    assert result.latest_job.progress_percentage == 65


@pytest.fixture
def mock_pipeline_service():
    return MagicMock(spec=ProjectProcessingPipelineService)


@pytest.fixture
def client_with_pipeline_mock(mock_pipeline_service):
    app.dependency_overrides[get_pipeline_service] = lambda: mock_pipeline_service
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_process_endpoint_returns_202(client_with_pipeline_mock, mock_pipeline_service):
    mock_pipeline_service.start_processing.return_value = ProcessProjectResponse(
        project_id=str(PROJECT_ID),
        job_id=str(JOB_ID),
        status=JobStatus.QUEUED,
        message="Project processing started",
        progress_percentage=0,
        current_step="queued",
    )

    response = client_with_pipeline_mock.post(f"/api/v1/projects/{PROJECT_ID}/process")

    assert response.status_code == 202
    body = response.json()
    assert body["success"] is True
    assert body["data"]["job_id"] == str(JOB_ID)
    mock_pipeline_service.start_processing.assert_called_once()


def test_status_endpoint(client_with_pipeline_mock, mock_pipeline_service):
    mock_pipeline_service.get_status.return_value = ProjectStatusRead(
        project_id=PROJECT_ID,
        status=ProjectStatus.PROCESSING,
        latest_job=ProjectProcessingJobRead(
            id=JOB_ID,
            created_at=NOW,
            updated_at=NOW,
            project_id=PROJECT_ID,
            job_type=JobType.FULL_PIPELINE,
            status=JobStatus.RUNNING,
            current_step="structure_analyzed",
            progress_percentage=40,
            error_message=None,
            started_at=NOW,
            completed_at=None,
        ),
    )

    response = client_with_pipeline_mock.get(f"/api/v1/projects/{PROJECT_ID}/status")

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["latest_job"]["progress_percentage"] == 40
    mock_pipeline_service.get_status.assert_called_once_with(PROJECT_ID)
