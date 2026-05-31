"""Mermaid diagram builder tests."""

from __future__ import annotations

import uuid
from unittest.mock import MagicMock

import pytest

from app.analyzers.mermaid_builders import MermaidDiagramBuilder
from app.models.enums import DiagramType
from app.schemas.tech_stack import TechStackSummarySchema
from app.services.explanation_context import ExplanationContext
from app.utils.mermaid_validator import validate_mermaid

PROJECT_ID = uuid.UUID("22222222-2222-4222-8222-222222222222")


@pytest.fixture
def full_context() -> ExplanationContext:
    tech = TechStackSummarySchema(
        natural_language_summary="React + FastAPI + PostgreSQL",
    )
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
        modules_text="- Frontend Module",
        api_endpoints_text="- GET /api/items",
        db_entities_text="- Item",
        relationships_text="- ItemList routes_to GET /api/items",
        code_intelligence_text="Analyzed files",
        file_summary_text="- frontend/App.tsx",
        languages="TypeScript, Python",
        has_frontend=True,
        has_backend=True,
        has_database=True,
        has_ai=False,
        has_auth=True,
        has_devops=False,
    )


@pytest.fixture
def frontend_only_context() -> ExplanationContext:
    tech = TechStackSummarySchema()
    tech.frontend.framework = "React"
    return ExplanationContext(
        project_id=PROJECT_ID,
        project_title="UI Only",
        project_description=None,
        tech_stack_summary=tech,
        tech_stack_text="React",
        structure_text="src/",
        modules_text="Not detected",
        api_endpoints_text="Not detected",
        db_entities_text="Not detected",
        relationships_text="Not detected",
        code_intelligence_text="Not detected",
        file_summary_text="- src/App.tsx",
        languages="TypeScript",
        has_frontend=True,
        has_backend=False,
        has_database=False,
        has_ai=False,
        has_auth=False,
        has_devops=False,
    )


def test_build_all_includes_core_diagrams(full_context):
    api_repo = MagicMock()
    api_repo.list_all_by_project.return_value = [
        MagicMock(method="GET", path="/api/items"),
    ]
    db_repo = MagicMock()
    db_repo.list_all_by_project.return_value = [
        MagicMock(entity_name="Item"),
        MagicMock(entity_name="Order"),
    ]

    builder = MermaidDiagramBuilder(api_endpoints=api_repo, db_entities=db_repo)
    drafts = builder.build_all(full_context)

    types = {draft.diagram_type for draft in drafts}
    assert DiagramType.ARCHITECTURE in types
    assert DiagramType.SEQUENCE in types
    assert DiagramType.MODULE in types
    assert DiagramType.DATABASE in types
    assert DiagramType.API_FLOW in types


def test_all_generated_diagrams_are_valid_mermaid(full_context):
    api_repo = MagicMock()
    api_repo.list_all_by_project.return_value = [
        MagicMock(method="POST", path="/api/login"),
    ]
    db_repo = MagicMock()
    db_repo.list_all_by_project.return_value = [MagicMock(entity_name="User")]

    builder = MermaidDiagramBuilder(api_endpoints=api_repo, db_entities=db_repo)
    for draft in builder.build_all(full_context):
        valid, error = validate_mermaid(draft.mermaid_code)
        assert valid is True, f"{draft.diagram_type}: {error}"
        assert draft.explanation


def test_frontend_only_adapts_architecture(frontend_only_context):
    builder = MermaidDiagramBuilder()
    draft = builder.build_architecture(frontend_only_context)

    assert "Backend" not in draft.mermaid_code
    assert "Frontend" in draft.mermaid_code
    valid, _ = validate_mermaid(draft.mermaid_code)
    assert valid is True


def test_no_database_skips_er_diagram(full_context):
    context = full_context
    context.has_database = False
    builder = MermaidDiagramBuilder(db_entities=MagicMock())
    assert builder.build_database(context) is None
