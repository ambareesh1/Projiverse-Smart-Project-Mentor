"""Production readiness — logging, errors, health, config validation."""

from __future__ import annotations

import uuid
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_db, get_pipeline_service
from app.core.config import Settings
from app.core.config_validation import validate_settings
from app.core.exceptions import (
    AppError,
    LLMProviderError,
    ProcessingJobError,
    ProjectNotFoundError,
)
from app.core.health import check_ai_provider, check_redis
from app.main import app
from app.models.enums import JobStatus, JobType, ProjectStatus
from app.services.project_processing_pipeline_service import (
    ProjectProcessingPipelineService,
    _failure_code_from_exc,
    _safe_error_message,
)

PROJECT_ID = uuid.UUID("22222222-2222-4222-8222-222222222222")
JOB_ID = uuid.UUID("55555555-5555-4555-8555-555555555555")


def test_app_error_public_message_is_user_safe():
    err = ProjectNotFoundError(str(PROJECT_ID))
    assert err.public_message == "Project not found."
    assert str(PROJECT_ID) not in err.public_message


def test_app_error_details_sanitize_secrets():
    err = AppError(
        "internal",
        details={"api_key": "secret", "project_id": str(PROJECT_ID)},
    )
    assert err.details == {"project_id": str(PROJECT_ID)}


def test_safe_error_message_hides_internal_errors():
    assert _safe_error_message(RuntimeError("secret stack detail")) == (
        "Project processing failed. Please try again."
    )
    assert _safe_error_message(ProcessingJobError("db exploded")) == (
        "Project processing failed. You can retry when ready."
    )


def test_failure_code_from_exc():
    assert _failure_code_from_exc(LLMProviderError("timeout")) == "LLM_PROVIDER_ERROR"
    assert _failure_code_from_exc(RuntimeError("boom")) == "PROCESSING_JOB_ERROR"


def test_unhandled_exception_returns_safe_message():
    @app.get("/__test_unhandled_error")
    async def _boom():
        raise RuntimeError("internal db password leaked")

    try:
        with TestClient(app, raise_server_exceptions=False) as test_client:
            response = test_client.get("/__test_unhandled_error")
        assert response.status_code == 500
        body = response.json()
        assert body["success"] is False
        assert body["error"]["code"] == "INTERNAL_ERROR"
        assert "password" not in body["error"]["message"].lower()
        assert "traceback" not in response.text.lower()
    finally:
        app.router.routes = [r for r in app.router.routes if getattr(r, "path", "") != "/__test_unhandled_error"]


def test_app_error_handler_returns_public_message(client: TestClient):
    @app.get("/__test_app_error")
    async def _raise():
        raise ProjectNotFoundError(str(PROJECT_ID))

    try:
        response = client.get("/__test_app_error")
        assert response.status_code == 404
        body = response.json()
        assert body["error"]["code"] == "PROJECT_NOT_FOUND"
        assert body["error"]["message"] == "Project not found."
        assert str(PROJECT_ID) not in body["error"]["message"]
    finally:
        app.router.routes = [r for r in app.router.routes if getattr(r, "path", "") != "/__test_app_error"]


def test_root_health_endpoint(client: TestClient):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["data"]["status"] == "ok"


@patch("app.main.check_redis")
def test_root_redis_health_ok(mock_redis, client: TestClient):
    mock_redis.return_value = {"status": "ok"}
    response = client.get("/health/redis")
    assert response.status_code == 200
    assert response.json()["data"]["status"] == "ok"


@patch("app.main.check_redis")
def test_root_redis_health_failure(mock_redis, client: TestClient):
    mock_redis.return_value = {"status": "error", "message": "Redis connection failed"}
    response = client.get("/health/redis")
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "HEALTH_CHECK_FAILED"


@patch("app.core.health.check_ai_provider")
def test_api_v1_ai_health_degraded(mock_ai, client: TestClient):
    mock_ai.return_value = {"status": "degraded", "message": "AI provider not configured"}
    response = client.get("/api/v1/health/ai")
    assert response.status_code == 200
    assert response.json()["data"]["status"] == "degraded"


def test_validate_settings_rejects_invalid_pagination():
    settings = Settings(default_page_size=200, max_page_size=100)
    result = validate_settings(settings)
    assert result.ok is False
    assert any("DEFAULT_PAGE_SIZE" in err for err in result.errors)


def test_validate_settings_rejects_negative_retries():
    settings = Settings(processing_max_retries=-1)
    result = validate_settings(settings)
    assert result.ok is False


def test_check_ai_provider_mock_mode():
    settings = Settings(ai_mock_mode=True, openrouter_api_key=None)
    with patch("app.core.health.settings", settings):
        result = check_ai_provider()
    assert result["status"] == "ok"
    assert result["mode"] == "mock"


def test_check_redis_returns_error_type_not_stack(monkeypatch):
    def _fail():
        raise ConnectionError("redis down")

    monkeypatch.setattr("redis.from_url", lambda *a, **k: (_ for _ in ()).throw(ConnectionError("redis down")))
    result = check_redis()
    assert result["status"] == "error"
    assert "traceback" not in str(result).lower()


def _build_pipeline_service() -> tuple[ProjectProcessingPipelineService, MagicMock]:
    db = MagicMock()
    service = ProjectProcessingPipelineService(db)
    service.projects = MagicMock()
    service.jobs = MagicMock()
    return service, db


def test_retry_failed_job_rejects_non_failed():
    service, _ = _build_pipeline_service()
    project = MagicMock()
    project.id = PROJECT_ID
    job = MagicMock()
    job.id = JOB_ID
    job.project_id = PROJECT_ID
    job.status = JobStatus.RUNNING
    job.retry_count = 0
    service.projects.get_by_id.return_value = project
    service.jobs.get_by_id.return_value = job

    with pytest.raises(ProcessingJobError) as exc_info:
        service.retry_failed_job(PROJECT_ID, JOB_ID)

    assert exc_info.value.code == "JOB_NOT_RETRYABLE"


def test_retry_failed_job_rejects_max_retries():
    service, _ = _build_pipeline_service()
    project = MagicMock()
    project.id = PROJECT_ID
    job = MagicMock()
    job.id = JOB_ID
    job.project_id = PROJECT_ID
    job.status = JobStatus.FAILED
    job.retry_count = 2
    service.projects.get_by_id.return_value = project
    service.jobs.get_by_id.return_value = job

    with patch("app.services.project_processing_pipeline_service.settings") as mock_settings:
        mock_settings.processing_max_retries = 2
        with pytest.raises(ProcessingJobError) as exc_info:
            service.retry_failed_job(PROJECT_ID, JOB_ID)

    assert exc_info.value.code == "MAX_RETRIES_EXCEEDED"


def test_retry_failed_job_resets_and_runs_inline():
    service, db = _build_pipeline_service()
    project = MagicMock()
    project.id = PROJECT_ID
    job = MagicMock()
    job.id = JOB_ID
    job.project_id = PROJECT_ID
    job.status = JobStatus.FAILED
    job.retry_count = 0
    service.projects.get_by_id.return_value = project
    service.jobs.get_by_id.return_value = job
    service.jobs.get_active_job.return_value = None
    service.jobs.reset_job_for_retry.return_value = job

    with patch.object(service, "execute_pipeline") as execute:
        result = service.retry_failed_job(PROJECT_ID, JOB_ID, run_inline=True)

    service.jobs.reset_job_for_retry.assert_called_once_with(job)
    execute.assert_called_once_with(PROJECT_ID, JOB_ID)
    assert result.retry_count == 0
    db.commit.assert_called()


@pytest.fixture
def client_with_pipeline_mock():
    mock_service = MagicMock(spec=ProjectProcessingPipelineService)
    app.dependency_overrides[get_pipeline_service] = lambda: mock_service
    yield TestClient(app), mock_service
    app.dependency_overrides.clear()


def test_retry_endpoint(client_with_pipeline_mock):
    client, mock_service = client_with_pipeline_mock
    from app.schemas.pipeline import RetryJobResponse

    mock_service.retry_failed_job.return_value = RetryJobResponse(
        project_id=str(PROJECT_ID),
        job_id=str(JOB_ID),
        status=JobStatus.QUEUED,
        message="Job retry started",
        retry_count=1,
    )

    response = client.post(f"/api/v1/projects/{PROJECT_ID}/jobs/{JOB_ID}/retry")
    assert response.status_code == 202
    assert response.json()["data"]["retry_count"] == 1


def test_health_db_uses_db_dependency():
    mock_db = MagicMock()
    app.dependency_overrides[get_db] = lambda: mock_db
    try:
        with patch("app.main.check_database", return_value={"status": "ok"}):
            client = TestClient(app)
            response = client.get("/health/db")
        assert response.status_code == 200
    finally:
        app.dependency_overrides.pop(get_db, None)
