"""Tech stack API route tests."""

from __future__ import annotations

import uuid
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_tech_stack_service
from app.main import app
from app.schemas.tech_stack import (
    AiMlStackSchema,
    BackendStackSchema,
    DatabaseStackSchema,
    FrontendStackSchema,
    TechStackResponse,
    TechStackSummarySchema,
)

PROJECT_ID = uuid.UUID("22222222-2222-4222-8222-222222222222")


@pytest.fixture
def mock_tech_stack_service():
    return MagicMock()


@pytest.fixture
def client_with_tech_stack_mock(mock_tech_stack_service):
    app.dependency_overrides[get_tech_stack_service] = lambda: mock_tech_stack_service
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_get_tech_stack(client_with_tech_stack_mock, mock_tech_stack_service):
    summary = TechStackSummarySchema(
        frontend=FrontendStackSchema(
            framework="React",
            language="TypeScript",
            evidence=["package.json"],
        ),
        backend=BackendStackSchema(
            framework="FastAPI",
            language="Python",
            evidence=["requirements.txt"],
        ),
        database=DatabaseStackSchema(type="PostgreSQL", evidence=[".env.example"]),
        ai_ml=AiMlStackSchema(
            detected=True,
            libraries=["OpenCV"],
            evidence=["requirements.txt"],
        ),
        confidence_score=0.82,
        natural_language_summary=(
            "This project appears to use React for frontend, FastAPI for backend."
        ),
    )
    mock_tech_stack_service.get_tech_stack.return_value = TechStackResponse(
        project_id=str(PROJECT_ID),
        tech_stack_summary=summary,
    )

    response = client_with_tech_stack_mock.get(f"/api/v1/projects/{PROJECT_ID}/tech-stack")

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["tech_stack_summary"]["frontend"]["framework"] == "React"
    assert body["data"]["tech_stack_summary"]["backend"]["framework"] == "FastAPI"
    mock_tech_stack_service.get_tech_stack.assert_called_once_with(PROJECT_ID, refresh=False)
