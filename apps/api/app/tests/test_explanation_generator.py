"""Explanation generator service and API tests."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.ai.llm_gateway import LLMGateway
from app.api.deps import get_explanation_generator_service
from app.main import app
from app.models.enums import ExplanationSectionType, ProjectStatus
from app.schemas.explanations import GenerateExplanationsResponse
from app.schemas.project import ProjectExplanationRead
from app.schemas.tech_stack import TechStackSummarySchema
from app.services.explanation_context import ExplanationContext
from app.services.explanation_section_specs import SECTION_SPECS
from app.services.project_explanation_generator_service import ProjectExplanationGeneratorService

PROJECT_ID = uuid.UUID("22222222-2222-4222-8222-222222222222")
JOB_ID = uuid.UUID("55555555-5555-4555-8555-555555555555")


@pytest.fixture
def sample_context() -> ExplanationContext:
    tech = TechStackSummarySchema(
        natural_language_summary="React frontend with FastAPI backend and PostgreSQL.",
    )
    tech.frontend.framework = "React"
    tech.backend.framework = "FastAPI"
    tech.database.type = "PostgreSQL"
    return ExplanationContext(
        project_id=PROJECT_ID,
        project_title="Shop App",
        project_description="A demo shop",
        tech_stack_summary=tech,
        tech_stack_text="React + FastAPI + PostgreSQL",
        structure_text="frontend/ and backend/ folders",
        modules_text="- Frontend Module (frontend): UI code",
        api_endpoints_text="- GET /api/items (handler: list_items, file: backend/routes.py)",
        db_entities_text="- Item (model, file: backend/models.py)",
        relationships_text="- ItemList frontend/routes_to GET /api/items",
        code_intelligence_text="Analyzed 5 source files.",
        file_summary_text="- frontend/App.tsx (role: frontend, lang: typescript)",
        languages="Python, TypeScript",
        has_frontend=True,
        has_backend=True,
        has_database=True,
        has_ai=False,
        has_auth=False,
        has_devops=False,
    )


@pytest.fixture
def mock_generator_service(sample_context):
    service = MagicMock(spec=ProjectExplanationGeneratorService)
    service.generate_explanations.return_value = GenerateExplanationsResponse(
        project_id=str(PROJECT_ID),
        job_id=str(JOB_ID),
        sections_generated=["overview", "basics", "architecture"],
        explanations=[
            ProjectExplanationRead(
                id=uuid.uuid4(),
                created_at=datetime.now(UTC),
                updated_at=datetime.now(UTC),
                project_id=PROJECT_ID,
                section_type=ExplanationSectionType.OVERVIEW,
                title="Project Overview",
                simple_explanation="This project is a shop app.",
                viva_explanation="Explain CRUD and API layers.",
                industry_explanation=None,
                content_json={"mock": True},
                display_order=1,
            ),
        ],
    )
    service.list_explanations.return_value = (
        service.generate_explanations.return_value.explanations,
        1,
    )
    return service


@pytest.fixture
def client_with_generator_mock(mock_generator_service):
    app.dependency_overrides[get_explanation_generator_service] = (
        lambda: mock_generator_service
    )
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_generate_explanations_endpoint(client_with_generator_mock, mock_generator_service):
    response = client_with_generator_mock.post(
        f"/api/v1/projects/{PROJECT_ID}/generate-explanations",
    )

    assert response.status_code == 202
    body = response.json()
    assert body["success"] is True
    assert body["data"]["sections_generated"]
    mock_generator_service.generate_explanations.assert_called_once_with(PROJECT_ID)


def test_list_explanations_endpoint(client_with_generator_mock, mock_generator_service):
    response = client_with_generator_mock.get(f"/api/v1/projects/{PROJECT_ID}/explanations")

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["items"][0]["section_type"] == "overview"
    mock_generator_service.list_explanations.assert_called_once()


def test_section_specs_skip_ai_when_not_detected(sample_context):
    ai_specs = [spec for spec in SECTION_SPECS if spec.section_type == ExplanationSectionType.AI]
    assert len(ai_specs) == 1
    assert ai_specs[0].include_if is not None
    assert ai_specs[0].include_if(sample_context) is False


def test_run_generation_with_mock_gateway(sample_context):
    db = MagicMock()
    gateway = LLMGateway(api_key="test", mock_mode=True)
    context_builder = MagicMock()
    context_builder.build.return_value = sample_context

    project = MagicMock()
    project.id = PROJECT_ID
    project.status = ProjectStatus.UPLOADED

    projects_repo = MagicMock()
    projects_repo.get_by_id.return_value = project

    explanations_repo = MagicMock()
    saved_rows = []

    def _upsert(**kwargs):
        row = MagicMock()
        for key, value in kwargs.items():
            setattr(row, key, value)
        row.id = uuid.uuid4()
        row.created_at = datetime.now(UTC)
        row.updated_at = datetime.now(UTC)
        saved_rows.append(row)
        return row

    explanations_repo.upsert_section.side_effect = _upsert
    explanations_repo.update.side_effect = lambda row: row

    job = MagicMock()
    job.id = JOB_ID

    service = ProjectExplanationGeneratorService(
        db,
        gateway=gateway,
        context_builder=context_builder,
    )
    service.projects = projects_repo
    service.explanations = explanations_repo

    sections, rows = service.run_generation(PROJECT_ID, job)

    assert "overview" in sections
    assert "basics" in sections
    assert "ai" not in sections
    assert len(rows) == len(sections)
    assert explanations_repo.upsert_section.call_count == len(sections)

    first_call = explanations_repo.upsert_section.call_args_list[0].kwargs
    assert first_call["section_type"] == ExplanationSectionType.OVERVIEW
    simple = first_call["simple_explanation"]
    assert "mock" in simple or "Shop App" in simple
    content_json = first_call.get("content_json") or {}
    assert "quality_score" in content_json
    assert "quality_badge" in content_json
