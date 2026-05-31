"""Viva preparation generation and API tests."""

from __future__ import annotations

import uuid
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_viva_prep_service
from app.main import app
from app.models.enums import ExplanationSectionType
from app.schemas.tech_stack import TechStackSummarySchema
from app.schemas.viva import VivaPrepRead, VivaQuestion
from app.services.explanation_context import ExplanationContext
from app.services.viva_builder import build_viva_questions
from app.services.viva_service import VivaPrepService

PROJECT_ID = uuid.UUID("33333333-3333-4333-8333-333333333333")


@pytest.fixture
def fullstack_context() -> ExplanationContext:
    tech = TechStackSummarySchema(
        natural_language_summary="React + FastAPI + PostgreSQL",
    )
    tech.frontend.framework = "React"
    tech.frontend.language = "TypeScript"
    tech.backend.framework = "FastAPI"
    tech.backend.language = "Python"
    tech.database.type = "PostgreSQL"
    tech.auth.detected = True
    tech.auth.type = "JWT"
    return ExplanationContext(
        project_id=PROJECT_ID,
        project_title="Shop App",
        project_description="An online shop for students",
        tech_stack_summary=tech,
        tech_stack_text="React + FastAPI + PostgreSQL",
        structure_text="frontend/ and backend/ folders",
        modules_text="- Shop UI (frontend)",
        api_endpoints_text="- GET /api/items (handler: list_items, file: backend/routes.py)",
        db_entities_text="- Item (model, file: backend/models.py)",
        relationships_text="- ItemList routes_to GET /api/items",
        code_intelligence_text="Analyzed files.",
        file_summary_text="- frontend/App.tsx (role: frontend, lang: typescript)",
        languages="Python, TypeScript",
        has_frontend=True,
        has_backend=True,
        has_database=True,
        has_ai=False,
        has_auth=True,
        has_devops=False,
    )


def test_build_viva_includes_core_categories(fullstack_context):
    questions = build_viva_questions(fullstack_context)
    categories = {q.category for q in questions}
    assert "basic" in categories
    assert "architecture" in categories
    assert "code" in categories
    assert "database" in categories
    assert "api" in categories
    assert "deployment" in categories
    assert "follow_up" in categories
    assert "ai_ml" not in categories


def test_viva_answers_are_speakable_length(fullstack_context):
    questions = build_viva_questions(fullstack_context)
    for q in questions:
        assert q.question_key
        assert q.suggested_answer
        assert len(q.suggested_answer.split()) <= 80
        assert q.common_mistakes
        assert q.confidence_tip
        assert q.difficulty in {"beginner", "intermediate", "advanced"}


def test_viva_service_persists(fullstack_context):
    db = MagicMock()
    context_builder = MagicMock()
    context_builder.build.return_value = fullstack_context

    project = MagicMock()
    project.id = PROJECT_ID

    projects_repo = MagicMock()
    projects_repo.get_by_id.return_value = project

    explanations_repo = MagicMock()

    def _upsert(**kwargs):
        row = MagicMock()
        for key, value in kwargs.items():
            setattr(row, key, value)
        row.id = uuid.uuid4()
        row.project_id = PROJECT_ID
        row.review_status = "pending"
        row.ai_confidence = 0.88
        return row

    explanations_repo.upsert_section.side_effect = _upsert
    explanations_repo.update.side_effect = lambda row: row
    explanations_repo.get_by_section.return_value = None

    service = VivaPrepService(db, context_builder=context_builder)
    service.projects = projects_repo
    service.explanations = explanations_repo

    result = service.generate_and_persist(PROJECT_ID)

    assert isinstance(result, VivaPrepRead)
    assert result.total_questions >= 10
    upsert_kwargs = explanations_repo.upsert_section.call_args.kwargs
    assert upsert_kwargs["section_type"] == ExplanationSectionType.VIVA
    assert "questions" in upsert_kwargs["content_json"]


@pytest.fixture
def mock_viva_service():
    return MagicMock(spec=VivaPrepService)


@pytest.fixture
def client_with_viva(mock_viva_service):
    app.dependency_overrides[get_viva_prep_service] = lambda: mock_viva_service
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_get_viva_endpoint(client_with_viva, mock_viva_service):
    mock_viva_service.get_viva.return_value = VivaPrepRead(
        id=uuid.uuid4(),
        project_id=PROJECT_ID,
        title="Viva Preparation",
        introduction="Practice aloud.",
        categories=["basic"],
        total_questions=1,
        questions=[
            VivaQuestion(
                question_key="project-purpose",
                category="basic",
                order=1,
                question="What is your project?",
                suggested_answer="It is a shop app built with React and FastAPI.",
                common_mistakes="Too long.",
                confidence_tip="Keep it short.",
                difficulty="beginner",
            ),
        ],
    )

    response = client_with_viva.get(f"/api/v1/projects/{PROJECT_ID}/viva")
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["total_questions"] == 1


def test_generate_viva_endpoint(client_with_viva, mock_viva_service):
    mock_viva_service.generate_and_persist.return_value = mock_viva_service.get_viva.return_value = VivaPrepRead(
        id=uuid.uuid4(),
        project_id=PROJECT_ID,
        title="Viva Preparation",
        introduction="Practice aloud.",
        categories=["basic"],
        total_questions=0,
        questions=[],
    )

    response = client_with_viva.post(f"/api/v1/projects/{PROJECT_ID}/viva/generate")
    assert response.status_code == 200
    mock_viva_service.generate_and_persist.assert_called_once_with(PROJECT_ID)
