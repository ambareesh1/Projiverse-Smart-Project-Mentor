"""Admin review API tests."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_admin_review_service
from app.main import app
from app.models.enums import ProjectStatus, ReviewStatus
from app.schemas.admin import AdminProjectListItem, AdminReviewActionResponse

PROJECT_ID = uuid.UUID("22222222-2222-4222-8222-222222222222")


@pytest.fixture
def mock_admin_service():
    return MagicMock()


@pytest.fixture
def client_with_admin_mock(mock_admin_service):
    app.dependency_overrides[get_admin_review_service] = lambda: mock_admin_service
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_list_admin_projects(client_with_admin_mock, mock_admin_service):
    mock_admin_service.list_projects.return_value = (
        [
            AdminProjectListItem(
                id=PROJECT_ID,
                title="Sample Todo App",
                owner_name="Test Student",
                owner_email="student@projiverse.dev",
                status=ProjectStatus.COMPLETED,
                review_status=ReviewStatus.PENDING,
                tech_stack_summary={"frontend": {"framework": "React"}},
                sections_count=8,
                created_at=datetime.now(UTC),
            ),
        ],
        1,
    )

    response = client_with_admin_mock.get("/api/v1/admin/projects")

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["items"][0]["review_status"] == "pending"


def test_approve_project(client_with_admin_mock, mock_admin_service):
    mock_admin_service.approve_project.return_value = AdminReviewActionResponse(
        project_id=PROJECT_ID,
        review_status=ReviewStatus.APPROVED,
        message="Project approved for publishing.",
    )

    response = client_with_admin_mock.post(f"/api/v1/admin/projects/{PROJECT_ID}/approve")

    assert response.status_code == 200
    assert response.json()["data"]["review_status"] == "approved"


def test_admin_access_denied_without_key(client_with_admin_mock):
    from app.core.config import settings

    original = settings.admin_api_key
    settings.admin_api_key = "secret-key"
    try:
        response = client_with_admin_mock.get("/api/v1/admin/projects")
        assert response.status_code == 401
        assert response.json()["error"]["code"] == "ADMIN_ACCESS_DENIED"
    finally:
        settings.admin_api_key = original


def test_validate_settings_requires_admin_key_in_production():
    from app.core.config_validation import validate_settings
    from app.core.config import Settings

    result = validate_settings(
        Settings(app_env="production", debug=False, admin_api_key=None, ai_mock_mode=True),
    )
    assert result.ok is False
    assert any("ADMIN_API_KEY" in err for err in result.errors)
