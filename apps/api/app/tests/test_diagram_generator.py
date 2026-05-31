"""Diagram generator service and API tests."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.analyzers.mermaid_builders import DiagramDraft
from app.api.deps import get_diagram_generator_service
from app.main import app
from app.models.enums import DiagramType
from app.schemas.diagrams import DiagramsResponse
from app.schemas.project import ProjectDiagramRead
from app.services.project_diagram_generator_service import ProjectDiagramGeneratorService

PROJECT_ID = uuid.UUID("22222222-2222-4222-8222-222222222222")


@pytest.fixture
def mock_diagram_service():
    return MagicMock(spec=ProjectDiagramGeneratorService)


@pytest.fixture
def client_with_diagram_mock(mock_diagram_service):
    app.dependency_overrides[get_diagram_generator_service] = lambda: mock_diagram_service
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_get_diagrams_endpoint(client_with_diagram_mock, mock_diagram_service):
    mock_diagram_service.get_diagrams.return_value = DiagramsResponse(
        project_id=str(PROJECT_ID),
        diagrams=[
            ProjectDiagramRead(
                id=uuid.uuid4(),
                created_at=datetime.now(UTC),
                project_id=PROJECT_ID,
                diagram_type=DiagramType.ARCHITECTURE,
                title="High-Level Architecture",
                mermaid_code="flowchart LR\n    User --> Frontend",
                explanation="Shows main layers.",
            ),
        ],
        total=1,
        from_cache=False,
    )

    response = client_with_diagram_mock.get(f"/api/v1/projects/{PROJECT_ID}/diagrams")

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["diagrams"][0]["diagram_type"] == "architecture"
    mock_diagram_service.get_diagrams.assert_called_once_with(PROJECT_ID, refresh=False)


def test_get_diagrams_refresh(client_with_diagram_mock, mock_diagram_service):
    mock_diagram_service.get_diagrams.return_value = DiagramsResponse(
        project_id=str(PROJECT_ID),
        diagrams=[],
        total=0,
    )

    response = client_with_diagram_mock.get(
        f"/api/v1/projects/{PROJECT_ID}/diagrams",
        params={"refresh": "true"},
    )

    assert response.status_code == 200
    mock_diagram_service.get_diagrams.assert_called_once_with(PROJECT_ID, refresh=True)


def test_generate_and_persist_validates_before_save():
    db = MagicMock()
    context = MagicMock()
    context.project_id = PROJECT_ID
    context_builder = MagicMock()
    context_builder.build.return_value = context

    draft = DiagramDraft(
        diagram_type=DiagramType.ARCHITECTURE,
        title="High-Level Architecture",
        mermaid_code=(
            "flowchart LR\n"
            '    User(["Student User"])\n'
            '    Frontend["React Frontend"]\n'
            "    User --> Frontend"
        ),
        explanation="Test diagram",
    )
    diagram_builder = MagicMock()
    diagram_builder.build_all.return_value = [draft]

    project = MagicMock()
    projects_repo = MagicMock()
    projects_repo.get_by_id.return_value = project

    diagrams_repo = MagicMock()

    service = ProjectDiagramGeneratorService(
        db,
        context_builder=context_builder,
        diagram_builder=diagram_builder,
    )
    service.projects = projects_repo
    service.diagrams = diagrams_repo

    rows = service.generate_and_persist(PROJECT_ID)

    assert len(rows) == 1
    diagrams_repo.replace_for_project.assert_called_once()
    db.commit.assert_called_once()
