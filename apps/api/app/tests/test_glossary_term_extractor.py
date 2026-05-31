"""Glossary term extractor tests."""

from __future__ import annotations

import uuid
from unittest.mock import MagicMock

from app.analyzers.glossary.term_extractor import GlossaryTermExtractor
from app.schemas.tech_stack import TechStackSummarySchema
from app.services.explanation_context import ExplanationContext

PROJECT_ID = uuid.UUID("22222222-2222-4222-8222-222222222222")


def _context(**overrides) -> ExplanationContext:
    tech = TechStackSummarySchema()
    tech.frontend.framework = "React"
    tech.backend.framework = "FastAPI"
    tech.database.type = "PostgreSQL"
    base = ExplanationContext(
        project_id=PROJECT_ID,
        project_title="Shop App",
        project_description=None,
        tech_stack_summary=tech,
        tech_stack_text="React + FastAPI",
        structure_text="structure",
        modules_text="- Frontend Module",
        api_endpoints_text="- GET /api/items",
        db_entities_text="- Item",
        relationships_text="Not detected",
        code_intelligence_text="summary",
        file_summary_text="- frontend/App.tsx",
        languages="TypeScript",
        has_frontend=True,
        has_backend=True,
        has_database=True,
        has_ai=False,
        has_auth=False,
        has_devops=False,
    )
    for key, value in overrides.items():
        setattr(base, key, value)
    return base


def test_extract_includes_core_terms_for_full_stack():
    api_repo = MagicMock()
    api_repo.list_all_by_project.return_value = [
        MagicMock(method="GET", path="/api/items", controller_file="backend/routes.py"),
    ]
    db_repo = MagicMock()
    db_repo.list_all_by_project.return_value = [
        MagicMock(entity_name="Item", source_file="models.py"),
    ]

    extractor = GlossaryTermExtractor(api_endpoints=api_repo, db_entities=db_repo)
    terms = {item.term for item in extractor.extract(_context(), [])}

    assert "Frontend" in terms
    assert "Backend" in terms
    assert "Database" in terms
    assert "REST API" in terms
    assert "Component" in terms


def test_extract_skips_ai_terms_when_not_detected():
    extractor = GlossaryTermExtractor()
    terms = {item.term for item in extractor.extract(_context(has_ai=False), [])}
    assert "AI Model" not in terms
    assert "Embedding" not in terms
