"""GitHub import API route tests with mocked service layer."""

from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_github_ingestion_service
from app.core.exceptions import InvalidGitHubUrlError
from app.main import app
from app.models.enums import ScanStatus
from app.services.github_ingestion_service import GitHubImportResult

PROJECT_ID = uuid.UUID("22222222-2222-4222-8222-222222222222")
UPLOAD_ID = uuid.UUID("33333333-3333-4333-8333-333333333333")


@pytest.fixture
def mock_github_service():
    return MagicMock()


@pytest.fixture
def client_with_github_mock(mock_github_service):
    app.dependency_overrides[get_github_ingestion_service] = lambda: mock_github_service
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_import_github_success(client_with_github_mock, mock_github_service):
    mock_github_service.import_from_github = AsyncMock(
        return_value=GitHubImportResult(
            project_id=PROJECT_ID,
            upload_id=UPLOAD_ID,
            total_files_detected=25,
            ignored_files_count=8,
            scan_status=ScanStatus.CLEAN,
        ),
    )

    response = client_with_github_mock.post(
        f"/api/v1/projects/{PROJECT_ID}/upload/github",
        json={"repo_url": "https://github.com/user/repo"},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["success"] is True
    assert body["data"]["project_id"] == str(PROJECT_ID)
    assert body["data"]["upload_id"] == str(UPLOAD_ID)
    assert body["data"]["total_files_detected"] == 25
    assert body["data"]["next_step"] == "analysis"


def test_import_github_invalid_url(client_with_github_mock, mock_github_service):
    mock_github_service.import_from_github = AsyncMock(
        side_effect=InvalidGitHubUrlError("Only github.com repository URLs are supported"),
    )

    response = client_with_github_mock.post(
        f"/api/v1/projects/{PROJECT_ID}/upload/github",
        json={"repo_url": "https://gitlab.com/user/repo"},
    )

    assert response.status_code == 400
    body = response.json()
    assert body["error"]["code"] == "INVALID_GITHUB_URL"
