"""Upload API route tests with mocked service layer."""

from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_upload_service
from app.core.exceptions import UploadValidationError, ZipSlipError
from app.main import app
from app.models.enums import ScanStatus
from app.services.upload_service import ZipUploadResult

PROJECT_ID = uuid.UUID("22222222-2222-4222-8222-222222222222")
UPLOAD_ID = uuid.UUID("33333333-3333-4333-8333-333333333333")


@pytest.fixture
def mock_upload_service():
    return MagicMock()


@pytest.fixture
def client_with_upload_mock(mock_upload_service):
    app.dependency_overrides[get_upload_service] = lambda: mock_upload_service
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_upload_zip_success(client_with_upload_mock, mock_upload_service):
    mock_upload_service.upload_zip = AsyncMock(
        return_value=ZipUploadResult(
            project_id=PROJECT_ID,
            upload_id=UPLOAD_ID,
            total_files_detected=10,
            ignored_files_count=3,
            scan_status=ScanStatus.CLEAN,
        ),
    )

    response = client_with_upload_mock.post(
        f"/api/v1/projects/{PROJECT_ID}/upload/zip",
        files={"file": ("project.zip", b"PK\x03\x04", "application/zip")},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["success"] is True
    assert body["data"]["project_id"] == str(PROJECT_ID)
    assert body["data"]["upload_id"] == str(UPLOAD_ID)
    assert body["data"]["total_files_detected"] == 10
    assert body["data"]["ignored_files_count"] == 3
    assert body["data"]["next_step"] == "analysis"


def test_upload_zip_validation_error(client_with_upload_mock, mock_upload_service):
    mock_upload_service.upload_zip = AsyncMock(
        side_effect=UploadValidationError("Only .zip files are accepted"),
    )

    response = client_with_upload_mock.post(
        f"/api/v1/projects/{PROJECT_ID}/upload/zip",
        files={"file": ("readme.txt", b"hello", "text/plain")},
    )

    assert response.status_code == 400
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "UPLOAD_VALIDATION_ERROR"


def test_upload_zip_slip_error(client_with_upload_mock, mock_upload_service):
    mock_upload_service.upload_zip = AsyncMock(
        side_effect=ZipSlipError("Path traversal is not allowed"),
    )

    response = client_with_upload_mock.post(
        f"/api/v1/projects/{PROJECT_ID}/upload/zip",
        files={"file": ("evil.zip", b"PK", "application/zip")},
    )

    assert response.status_code == 400
    body = response.json()
    assert body["error"]["code"] == "ZIP_SLIP_DETECTED"
