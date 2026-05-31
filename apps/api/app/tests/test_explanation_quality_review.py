"""Explanation quality review agent tests."""

from __future__ import annotations

import uuid
from unittest.mock import MagicMock

import pytest

from app.ai.explanation_parser import ParsedExplanation
from app.ai.quality_review_parser import (
    QualityReviewResult,
    merge_review_into_content_json,
    parse_quality_review_response,
)
from app.models.enums import ExplanationSectionType
from app.services.explanation_quality_review_service import ExplanationQualityReviewService
from app.services.explanation_section_specs import SECTION_SPECS
from app.schemas.tech_stack import TechStackSummarySchema
from app.services.explanation_context import ExplanationContext
from app.utils.explanation_quality_heuristics import run_heuristic_review
from app.utils.review_confidence import quality_badge_from_score

PROJECT_ID = uuid.UUID("22222222-2222-4222-8222-222222222222")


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
def good_parsed(sample_context) -> ParsedExplanation:
    return ParsedExplanation(
        simple_explanation=(
            "This project is a shop app built with React and FastAPI. "
            "The frontend lives in frontend/App.tsx and talks to backend/routes.py. "
            "An API (Application Programming Interface) connects the UI to server logic."
        ),
        viva_explanation="Explain how frontend/App.tsx calls GET /api/items.",
        industry_explanation="Add validation, logging, and deployment automation.",
        content_json={
            "file_references": ["frontend/App.tsx", "backend/routes.py"],
            "bullet_points": ["React UI", "FastAPI backend"],
            "not_detected": [],
        },
    )


@pytest.fixture
def poor_parsed() -> ParsedExplanation:
    return ParsedExplanation(
        simple_explanation="It leverages a holistic paradigm.",
        content_json={"raw_response": True},
    )


def test_heuristic_review_flags_poor_content(poor_parsed, sample_context):
    spec = SECTION_SPECS[0]
    result = run_heuristic_review(
        poor_parsed,
        section_type=spec.section_type,
        context=sample_context,
    )
    assert result.should_regenerate is True
    assert result.quality_notes
    assert result.quality_score < 0.75


def test_heuristic_review_scores_good_content(good_parsed, sample_context):
    spec = SECTION_SPECS[0]
    result = run_heuristic_review(
        good_parsed,
        section_type=spec.section_type,
        context=sample_context,
    )
    assert result.quality_score >= 0.65


def test_quality_badge_mapping():
    assert quality_badge_from_score(0.9) == "good"
    assert quality_badge_from_score(0.7) == "needs_review"
    assert quality_badge_from_score(0.4) == "low_confidence"


def test_parse_quality_review_response():
    payload = """
    {
      "quality_score": 0.72,
      "quality_notes": ["Add more file references."],
      "dimensions": {"simple_language": 0.8},
      "should_regenerate": false
    }
    """
    review = parse_quality_review_response(payload)
    assert review is not None
    assert review.quality_score == 0.72
    assert review.quality_badge == "needs_review"


def test_merge_review_into_content_json():
    review = QualityReviewResult(
        quality_score=0.81,
        quality_notes=["Looks good"],
        dimensions={"simple_language": 0.9},
    )
    merged = merge_review_into_content_json({"file_references": ["a.py"]}, review)
    assert merged["quality_score"] == 0.81
    assert merged["quality_badge"] == "good"
    assert merged["quality_notes"] == ["Looks good"]


def test_quality_review_service_mock_mode(good_parsed, sample_context):
    db = MagicMock()
    glossary_repo = MagicMock()
    glossary_repo.list_all_by_project.return_value = []
    service = ExplanationQualityReviewService(db)
    service.glossary = glossary_repo
    service.gateway = MagicMock(mock_mode=True)

    spec = next(item for item in SECTION_SPECS if item.section_type == ExplanationSectionType.OVERVIEW)
    review = service.review_section(
        good_parsed,
        spec=spec,
        context=sample_context,
        project_id=PROJECT_ID,
    )
    assert 0.0 <= review.quality_score <= 1.0
    enriched = service.enrich_parsed_explanation(good_parsed, review)
    assert enriched.content_json["quality_score"] == review.quality_score
    assert enriched.content_json["quality_badge"] in {"good", "needs_review", "low_confidence"}
