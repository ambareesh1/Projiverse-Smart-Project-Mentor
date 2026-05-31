"""Glossary generator service and API tests."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.analyzers.glossary.term_extractor import TermEvidence
from app.api.deps import get_glossary_generator_service
from app.main import app
from app.models.enums import DifficultyLevel
from app.schemas.glossary import GlossaryResponse, HighlightTermsResponse
from app.schemas.project import ProjectGlossaryTermRead
from app.schemas.tech_stack import TechStackSummarySchema
from app.services.explanation_context import ExplanationContext
from app.services.glossary_generator_service import GlossaryGeneratorService

PROJECT_ID = uuid.UUID("22222222-2222-4222-8222-222222222222")
SECTION_ID = uuid.UUID("66666666-6666-4666-8666-666666666666")


@pytest.fixture
def sample_context() -> ExplanationContext:
    tech = TechStackSummarySchema(natural_language_summary="React + FastAPI + PostgreSQL")
    tech.frontend.framework = "React"
    tech.backend.framework = "FastAPI"
    tech.database.type = "PostgreSQL"
    tech.auth.detected = True
    return ExplanationContext(
        project_id=PROJECT_ID,
        project_title="Shop App",
        project_description="Demo",
        tech_stack_summary=tech,
        tech_stack_text="React + FastAPI + PostgreSQL",
        structure_text="frontend/ and backend/",
        modules_text="- Frontend Module (frontend): UI",
        api_endpoints_text="- GET /api/items (handler: list_items, file: backend/routes.py)",
        db_entities_text="- Item (model, file: backend/models.py)",
        relationships_text="Not detected",
        code_intelligence_text="Analyzed files",
        file_summary_text="- frontend/App.tsx (role: frontend, lang: typescript)",
        languages="TypeScript, Python",
        has_frontend=True,
        has_backend=True,
        has_database=True,
        has_ai=False,
        has_auth=True,
        has_devops=False,
    )


@pytest.fixture
def mock_glossary_service():
    return MagicMock(spec=GlossaryGeneratorService)


@pytest.fixture
def client_with_glossary_mock(mock_glossary_service):
    app.dependency_overrides[get_glossary_generator_service] = lambda: mock_glossary_service
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_get_glossary_endpoint(client_with_glossary_mock, mock_glossary_service):
    mock_glossary_service.get_glossary.return_value = GlossaryResponse(
        project_id=str(PROJECT_ID),
        terms=[
            ProjectGlossaryTermRead(
                id=uuid.uuid4(),
                created_at=datetime.now(UTC),
                project_id=PROJECT_ID,
                term="Frontend",
                simple_meaning="The user-facing part of the app.",
                technical_meaning="Client-side UI layer.",
                used_where_in_project="Detected in frontend files.",
                example="React pages and components.",
                resource_url="https://react.dev/learn",
                difficulty_level=DifficultyLevel.BEGINNER,
            ),
        ],
        total=1,
    )

    response = client_with_glossary_mock.get(f"/api/v1/projects/{PROJECT_ID}/glossary")

    assert response.status_code == 200
    body = response.json()
    assert body["data"]["terms"][0]["term"] == "Frontend"
    mock_glossary_service.get_glossary.assert_called_once_with(PROJECT_ID, refresh=False)


def test_highlight_terms_endpoint(client_with_glossary_mock, mock_glossary_service):
    mock_glossary_service.get_highlight_terms.return_value = HighlightTermsResponse(
        project_id=str(PROJECT_ID),
        section_id=str(SECTION_ID),
        section_type="overview",
        title="Project Overview",
        text="The Frontend calls the REST API.",
        matches=[],
    )

    response = client_with_glossary_mock.get(
        f"/api/v1/projects/{PROJECT_ID}/highlight-terms",
        params={"section_id": str(SECTION_ID)},
    )

    assert response.status_code == 200
    mock_glossary_service.get_highlight_terms.assert_called_once_with(PROJECT_ID, SECTION_ID)


def test_generate_and_persist_builds_terms(sample_context):
    db = MagicMock()
    context_builder = MagicMock()
    context_builder.build.return_value = sample_context

    term_extractor = MagicMock()
    term_extractor.extract.return_value = [
        TermEvidence("Frontend", "Detected in frontend files.", "tech_stack"),
        TermEvidence("REST API", "GET /api/items", "api_endpoints"),
    ]

    project = MagicMock()
    projects_repo = MagicMock()
    projects_repo.get_by_id.return_value = project

    glossary_repo = MagicMock()
    explanations_repo = MagicMock()
    explanations_repo.list_all_by_project.return_value = []

    service = GlossaryGeneratorService(
        db,
        context_builder=context_builder,
        term_extractor=term_extractor,
    )
    service.projects = projects_repo
    service.glossary = glossary_repo
    service.explanations = explanations_repo

    rows = service.generate_and_persist(PROJECT_ID)

    assert len(rows) == 2
    assert rows[0].term == "Frontend"
    assert rows[0].resource_url
    glossary_repo.replace_for_project.assert_called_once()
    db.commit.assert_called_once()
