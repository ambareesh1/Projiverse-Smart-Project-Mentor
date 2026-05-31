"""Code intelligence API route tests."""

from __future__ import annotations

import uuid
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_code_intelligence_service
from app.main import app
from app.schemas.code_intelligence import (
    CodeIntelligencePayloadSchema,
    CodeIntelligenceResponse,
    FileIntelligenceSchema,
)

PROJECT_ID = uuid.UUID("22222222-2222-4222-8222-222222222222")


@pytest.fixture
def mock_code_intelligence_service():
    return MagicMock()


@pytest.fixture
def client_with_code_intel_mock(mock_code_intelligence_service):
    app.dependency_overrides[get_code_intelligence_service] = lambda: mock_code_intelligence_service
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_get_code_intelligence(client_with_code_intel_mock, mock_code_intelligence_service):
    mock_code_intelligence_service.get_code_intelligence.return_value = CodeIntelligenceResponse(
        project_id=str(PROJECT_ID),
        intelligence=CodeIntelligencePayloadSchema(
            files=[
                FileIntelligenceSchema(
                    file_path="backend/routes.py",
                    detected_symbols=[],
                    api_routes=[],
                ),
            ],
            summary="Analyzed 1 source file.",
        ),
    )

    response = client_with_code_intel_mock.get(
        f"/api/v1/projects/{PROJECT_ID}/code-intelligence",
    )

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["intelligence"]["summary"]
    mock_code_intelligence_service.get_code_intelligence.assert_called_once_with(
        PROJECT_ID,
        refresh=False,
    )
