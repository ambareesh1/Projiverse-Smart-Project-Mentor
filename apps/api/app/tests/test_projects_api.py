"""Project API route tests with mocked service layer."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_project_service
from app.core.exceptions import ProjectNotFoundError
from app.main import app
from app.models.enums import ProjectSourceType, ProjectStatus
from app.schemas.project import ProjectRead

SEED_PROJECT_ID = uuid.UUID("22222222-2222-4222-8222-222222222222")
SEED_USER_ID = uuid.UUID("11111111-1111-4111-8111-111111111111")
NOW = datetime.now(UTC)


def _sample_project() -> ProjectRead:
    return ProjectRead(
        id=SEED_PROJECT_ID,
        owner_user_id=SEED_USER_ID,
        title="Sample Todo App",
        description="Demo project",
        source_type=ProjectSourceType.ZIP,
        status=ProjectStatus.COMPLETED,
        tech_stack_summary={"frontend": ["React"]},
        created_at=NOW,
        updated_at=NOW,
    )


@pytest.fixture
def mock_service():
    return MagicMock()


@pytest.fixture
def client_with_mock(mock_service):
    app.dependency_overrides[get_project_service] = lambda: mock_service
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_create_project_returns_envelope(client_with_mock, mock_service):
    mock_service.create_project.return_value = _sample_project()

    response = client_with_mock.post(
        "/api/v1/projects",
        json={
            "owner_user_id": str(SEED_USER_ID),
            "title": "Sample Todo App",
            "source_type": "zip",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["success"] is True
    assert body["data"]["title"] == "Sample Todo App"
    assert body["message"] == "Project created successfully"


def test_list_projects_pagination(client_with_mock, mock_service):
    mock_service.list_projects.return_value = ([_sample_project()], 1)

    response = client_with_mock.get("/api/v1/projects?page=1&page_size=10&status=completed")

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["pagination"]["total"] == 1
    assert len(body["data"]["items"]) == 1
    mock_service.list_projects.assert_called_once()


def test_get_project_not_found(client_with_mock, mock_service):
    mock_service.get_project.side_effect = ProjectNotFoundError(str(SEED_PROJECT_ID))

    response = client_with_mock.get(f"/api/v1/projects/{SEED_PROJECT_ID}")

    assert response.status_code == 404
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "PROJECT_NOT_FOUND"


def test_delete_project(client_with_mock, mock_service):
    response = client_with_mock.delete(f"/api/v1/projects/{SEED_PROJECT_ID}")

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    mock_service.delete_project.assert_called_once_with(SEED_PROJECT_ID)
