"""Learning roadmap generation and API tests."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_learning_roadmap_service
from app.main import app
from app.models.enums import ExplanationSectionType
from app.schemas.learning_roadmap import LearningRoadmapRead, LearningRoadmapStep
from app.schemas.tech_stack import TechStackSummarySchema
from app.services.explanation_context import ExplanationContext
from app.services.learning_roadmap_builder import build_learning_roadmap_steps
from app.services.learning_roadmap_service import LearningRoadmapService

PROJECT_ID = uuid.UUID("22222222-2222-4222-8222-222222222222")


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
        project_description="Demo shop",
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


def test_build_roadmap_includes_core_fullstack_steps(fullstack_context):
    steps = build_learning_roadmap_steps(fullstack_context)
    titles = [step.concept_title.lower() for step in steps]
    assert any("html" in title for title in titles)
    assert any("react" in title or "component" in title for title in titles)
    assert any("api" in title for title in titles)
    assert any("backend" in title or "route" in title for title in titles)
    assert any("database" in title or "crud" in title for title in titles)
    assert any("auth" in title for title in titles)
    assert steps[0].order == 1
    assert steps[-1].concept_title.lower().startswith("learn deployment")


def test_roadmap_steps_have_required_fields(fullstack_context):
    steps = build_learning_roadmap_steps(fullstack_context)
    for step in steps:
        assert step.step_key
        assert step.simple_explanation
        assert step.why_it_matters
        assert step.project_usage
        assert step.difficulty in {"beginner", "intermediate", "advanced"}
        assert step.resource_url.startswith("http")


def test_learning_roadmap_service_persists(fullstack_context):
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
        row.ai_confidence = 0.9
        return row

    explanations_repo.upsert_section.side_effect = _upsert
    explanations_repo.update.side_effect = lambda row: row
    explanations_repo.get_by_section.return_value = None

    service = LearningRoadmapService(db, context_builder=context_builder)
    service.projects = projects_repo
    service.explanations = explanations_repo

    result = service.generate_and_persist(PROJECT_ID)

    assert isinstance(result, LearningRoadmapRead)
    assert result.total_steps >= 5
    assert result.steps[0].order == 1
    upsert_kwargs = explanations_repo.upsert_section.call_args.kwargs
    assert upsert_kwargs["section_type"] == ExplanationSectionType.LEARNING_ROADMAP


@pytest.fixture
def mock_roadmap_service():
    return MagicMock(spec=LearningRoadmapService)


@pytest.fixture
def client_with_roadmap(mock_roadmap_service):
    app.dependency_overrides[get_learning_roadmap_service] = lambda: mock_roadmap_service
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_learning_roadmap_endpoint(client_with_roadmap, mock_roadmap_service):
    mock_roadmap_service.get_roadmap.return_value = LearningRoadmapRead(
        id=uuid.uuid4(),
        project_id=PROJECT_ID,
        title="Your Learning Path",
        introduction="Start here.",
        total_steps=1,
        steps=[
            LearningRoadmapStep(
                step_key="project-overview",
                order=1,
                concept_title="Understand the project",
                simple_explanation="Read the overview.",
                why_it_matters="First viva question.",
                project_usage="Open README.",
                difficulty="beginner",
                resource_url="https://example.com",
                resource_label="Learn more",
            ),
        ],
    )

    response = client_with_roadmap.get(f"/api/v1/projects/{PROJECT_ID}/learning-roadmap")
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["total_steps"] == 1
    assert body["data"]["steps"][0]["step_key"] == "project-overview"
