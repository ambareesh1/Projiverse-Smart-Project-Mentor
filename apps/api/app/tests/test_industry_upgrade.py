"""Industry upgrade advisor generation and API tests."""

from __future__ import annotations

import uuid
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_industry_upgrade_service
from app.main import app
from app.models.enums import ExplanationSectionType
from app.schemas.industry_upgrade import IndustryImprovement, IndustryUpgradeRead
from app.schemas.tech_stack import TechStackSummarySchema
from app.services.explanation_context import ExplanationContext
from app.services.industry_upgrade_builder import build_industry_upgrade
from app.services.industry_upgrade_service import IndustryUpgradeService

PROJECT_ID = uuid.UUID("44444444-4444-4444-8444-444444444444")


@pytest.fixture
def fullstack_context() -> ExplanationContext:
    tech = TechStackSummarySchema(
        natural_language_summary="React + FastAPI + PostgreSQL",
    )
    tech.frontend.framework = "React"
    tech.backend.framework = "FastAPI"
    tech.database.type = "PostgreSQL"
    tech.auth.detected = True
    tech.auth.type = "JWT"
    tech.devops.docker = True
    tech.devops.ci_cd = ["GitHub Actions"]
    return ExplanationContext(
        project_id=PROJECT_ID,
        project_title="Shop App",
        project_description="An online shop",
        tech_stack_summary=tech,
        tech_stack_text="React + FastAPI + PostgreSQL",
        structure_text="frontend/ and backend/ folders",
        modules_text="- Shop UI (frontend)\n- API (backend)",
        api_endpoints_text="- GET /api/items (handler: list_items, file: backend/routes.py)",
        db_entities_text="- Item (model, file: backend/models.py)",
        relationships_text="- ItemList routes_to GET /api/items",
        code_intelligence_text="Uses pydantic schemas and exception handlers.",
        file_summary_text=(
            "- backend/routes.py (role: backend, lang: python)\n"
            "- backend/tests/test_items.py (role: test, lang: python)\n"
            "- Dockerfile (role: devops, lang: unknown)\n"
            "- .github/workflows/ci.yml (role: devops, lang: yaml)\n"
            "- .env.example (role: config, lang: unknown)"
        ),
        languages="Python, TypeScript",
        has_frontend=True,
        has_backend=True,
        has_database=True,
        has_ai=False,
        has_auth=True,
        has_devops=True,
    )


def test_build_industry_upgrade_has_maturity_and_improvements(fullstack_context):
    draft = build_industry_upgrade(fullstack_context)
    assert draft.maturity_level in {
        "basic_college_project",
        "good_academic_project",
        "industry_ready_foundation",
        "production_ready",
    }
    assert 0 <= draft.maturity_score <= 100
    assert draft.encouragement
    assert "college" in draft.encouragement.lower() or "industry" in draft.encouragement.lower()
    assert len(draft.improvements) >= 8
    areas = {item.area for item in draft.improvements}
    assert "validation" in areas
    assert "testing" in areas
    assert "docker" in areas


def test_industry_upgrade_uses_encouraging_tone(fullstack_context):
    draft = build_industry_upgrade(fullstack_context)
    assert "terrible" not in draft.encouragement.lower()
    assert "bad project" not in draft.encouragement.lower()
    for item in draft.improvements:
        assert item.why_it_matters
        assert item.how_to_add
        assert item.priority in {"high", "medium", "optional"}
        assert item.difficulty in {"beginner_friendly", "advanced"}


def test_industry_upgrade_service_persists(fullstack_context):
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

    service = IndustryUpgradeService(db, context_builder=context_builder)
    service.projects = projects_repo
    service.explanations = explanations_repo

    result = service.generate_and_persist(PROJECT_ID)

    assert isinstance(result, IndustryUpgradeRead)
    assert result.total_improvements >= 8
    upsert_kwargs = explanations_repo.upsert_section.call_args.kwargs
    assert upsert_kwargs["section_type"] == ExplanationSectionType.INDUSTRY
    assert "improvements" in upsert_kwargs["content_json"]


@pytest.fixture
def mock_industry_service():
    return MagicMock(spec=IndustryUpgradeService)


@pytest.fixture
def client_with_industry(mock_industry_service):
    app.dependency_overrides[get_industry_upgrade_service] = lambda: mock_industry_service
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_get_industry_upgrade_endpoint(client_with_industry, mock_industry_service):
    mock_industry_service.get_upgrade.return_value = IndustryUpgradeRead(
        id=uuid.uuid4(),
        project_id=PROJECT_ID,
        title="Industry Upgrade Advisor",
        introduction="Improve your project step by step.",
        maturity_level="good_academic_project",
        maturity_label="Good academic project",
        maturity_score=52,
        encouragement="Your project is good for college submission.",
        present_areas=["docker"],
        total_improvements=1,
        missing_count=0,
        improvements=[
            IndustryImprovement(
                improvement_key="docker",
                area="docker",
                ui_group="deployment",
                title="Containerize with Docker",
                why_it_matters="Consistency.",
                how_to_add="Add Dockerfile.",
                difficulty="beginner_friendly",
                priority="medium",
                example_file_location="Dockerfile",
                already_present=True,
            ),
        ],
    )

    response = client_with_industry.get(f"/api/v1/projects/{PROJECT_ID}/industry-upgrade")
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["maturity_score"] == 52


def test_generate_industry_upgrade_endpoint(client_with_industry, mock_industry_service):
    mock_industry_service.generate_and_persist.return_value = mock_industry_service.get_upgrade.return_value = IndustryUpgradeRead(
        id=uuid.uuid4(),
        project_id=PROJECT_ID,
        title="Industry Upgrade Advisor",
        introduction="Improve your project step by step.",
        maturity_level="good_academic_project",
        maturity_label="Good academic project",
        maturity_score=52,
        encouragement="Your project is good for college submission.",
        present_areas=[],
        total_improvements=0,
        missing_count=0,
        improvements=[],
    )

    response = client_with_industry.post(f"/api/v1/projects/{PROJECT_ID}/industry-upgrade/generate")
    assert response.status_code == 200
    mock_industry_service.generate_and_persist.assert_called_once_with(PROJECT_ID)
