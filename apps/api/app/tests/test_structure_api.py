"""Structure API route tests."""

from __future__ import annotations

import uuid
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_structure_service
from app.main import app
from app.models.enums import ModuleType
from app.schemas.structure import (
    ImportantFileSchema,
    ProjectStructureResponse,
    ProjectStructureSchema,
    StructureModuleSchema,
    StructureTreeNodeSchema,
)

PROJECT_ID = uuid.UUID("22222222-2222-4222-8222-222222222222")


@pytest.fixture
def mock_structure_service():
    return MagicMock()


@pytest.fixture
def client_with_structure_mock(mock_structure_service):
    app.dependency_overrides[get_structure_service] = lambda: mock_structure_service
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_get_structure_endpoint(client_with_structure_mock, mock_structure_service):
    mock_structure_service.get_structure.return_value = ProjectStructureResponse(
        project_id=str(PROJECT_ID),
        structure=ProjectStructureSchema(
            tree=[
                StructureTreeNodeSchema(
                    path="components",
                    name="components",
                    type="directory",
                    role="frontend",
                    explanation="The components folder contains reusable UI pieces.",
                    children=[],
                ),
            ],
            important_files=[
                ImportantFileSchema(
                    path="package.json",
                    file_name="package.json",
                    role="config",
                    explanation="package.json lists JavaScript dependencies.",
                ),
            ],
            modules=[
                StructureModuleSchema(
                    name="Frontend Module",
                    module_type=ModuleType.FRONTEND,
                    description="UI code",
                    related_files=["src/components/App.tsx"],
                    paths=["src/components"],
                ),
            ],
            student_explanation="The project is divided into frontend and backend areas.",
        ),
        persisted_modules=[],
    )

    response = client_with_structure_mock.get(f"/api/v1/projects/{PROJECT_ID}/structure")

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["structure"]["tree"][0]["role"] == "frontend"
    assert body["data"]["structure"]["student_explanation"]
    mock_structure_service.get_structure.assert_called_once_with(PROJECT_ID, refresh=False)
