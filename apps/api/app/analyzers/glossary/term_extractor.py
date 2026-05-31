"""Extract relevant glossary terms from project analysis."""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.analyzers.glossary.term_catalog import CANONICAL_TERMS, TermDefinition
from app.models.enums import DifficultyLevel, ExplanationSectionType
from app.models.project_content import ProjectExplanation
from app.repositories.project_child_repository import (
    ProjectApiEndpointRepository,
    ProjectDatabaseEntityRepository,
    ProjectFileRepository,
)
from app.schemas.tech_stack import TechStackSummarySchema
from app.services.explanation_context import ExplanationContext

_PROJECT_WORD = re.compile(r"\b[A-Z][a-zA-Z0-9]{2,}\b")


@dataclass
class TermEvidence:
    term: str
    used_where: str
    source: str


class GlossaryTermExtractor:
    """Selects meaningful glossary terms grounded in project evidence."""

    def __init__(
        self,
        *,
        files: ProjectFileRepository | None = None,
        api_endpoints: ProjectApiEndpointRepository | None = None,
        db_entities: ProjectDatabaseEntityRepository | None = None,
    ) -> None:
        self._files = files
        self._api_endpoints = api_endpoints
        self._db_entities = db_entities

    def extract(
        self,
        context: ExplanationContext,
        explanations: list[ProjectExplanation],
    ) -> list[TermEvidence]:
        evidence: dict[str, TermEvidence] = {}

        def add(term: str, used_where: str, source: str) -> None:
            normalized = _normalize_term_key(term)
            if not normalized or normalized in evidence:
                return
            if normalized in CANONICAL_TERMS:
                evidence[normalized] = TermEvidence(
                    term=CANONICAL_TERMS[normalized].term,
                    used_where=used_where,
                    source=source,
                )
            elif _is_project_specific_term(term):
                evidence[normalized] = TermEvidence(
                    term=term,
                    used_where=used_where,
                    source=source,
                )

        self._add_from_tech_stack(context, add)
        self._add_from_modules(context, add)
        self._add_from_endpoints(context, add)
        self._add_from_entities(context, add)
        self._add_from_explanations(explanations, add)

        return sorted(evidence.values(), key=lambda item: item.term.lower())

    def _add_from_tech_stack(self, context: ExplanationContext, add) -> None:
        tech = context.tech_stack_summary
        if context.has_frontend:
            add("Frontend", "Detected in frontend files and tech stack.", "tech_stack")
            add("Component", "Frontend UI files suggest reusable components.", "tech_stack")
            add("State", "Frontend apps usually manage changing UI state.", "tech_stack")
        if context.has_backend:
            add("Backend", "Detected in backend files and tech stack.", "tech_stack")
            add("Service", "Backend business logic layer.", "tech_stack")
            add("Controller", "Backend route/controller files.", "tech_stack")
        if context.has_database:
            add("Database", tech.database.type, "tech_stack")
            add("Table", f"Database type: {tech.database.type}", "tech_stack")
            add("Model", "Database models or schemas detected.", "tech_stack")
            add("ORM", "Object mapping to database tables.", "tech_stack")
            add("Migration", "Schema migration files may exist.", "tech_stack")

        if context.has_auth:
            add("Authentication", "Auth libraries or routes detected.", "tech_stack")
            add("JWT", "Token-based auth patterns detected.", "tech_stack")
            add("Middleware", "Auth middleware may protect routes.", "tech_stack")

        if context.has_ai:
            add("AI Model", "AI/ML libraries detected.", "tech_stack")
            add("Embedding", "Embeddings may power search or Q&A.", "tech_stack")
            add("Vector DB", "Vector search may store embeddings.", "tech_stack")

        if context.has_devops:
            add("Docker", "Docker or container files detected.", "tech_stack")

        if context.has_frontend or context.has_backend:
            add("API", "Frontend and backend communicate through APIs.", "tech_stack")
        if self._has_rest_api(context):
            add("REST API", "HTTP endpoints detected in backend routes.", "tech_stack")

        self._add_framework_terms(tech, add)

    def _add_framework_terms(self, tech: TechStackSummarySchema, add) -> None:
        frontend = tech.frontend.framework.lower()
        backend = tech.backend.framework.lower()
        if "react" in frontend:
            add("Component", "React component files.", "framework")
            add("Hook", "React hooks such as useState.", "framework")
            add("Props", "Props passed between React components.", "framework")
            add("State", "Component state in React.", "framework")
        if "next" in frontend:
            add("Frontend", "Next.js frontend framework.", "framework")
        if "fastapi" in backend:
            add("Controller", "FastAPI route handlers.", "framework")
            add("Middleware", "FastAPI middleware stack.", "framework")
        if "express" in backend:
            add("Controller", "Express route handlers.", "framework")
        if "django" in backend:
            add("Model", "Django models.", "framework")
            add("Migration", "Django migrations.", "framework")

    def _add_from_modules(self, context: ExplanationContext, add) -> None:
        for line in context.modules_text.splitlines():
            if line.startswith("- "):
                add("Backend", line[2:], "modules")

    def _add_from_endpoints(self, context: ExplanationContext, add) -> None:
        if self._api_endpoints is None:
            return
        endpoints = self._api_endpoints.list_all_by_project(context.project_id)[:5]
        if not endpoints:
            return
        sample = f"{endpoints[0].method} {endpoints[0].path}"
        add("API", sample, "api_endpoints")
        add("REST API", sample, "api_endpoints")
        if endpoints[0].controller_file:
            add("Controller", endpoints[0].controller_file, "api_endpoints")

    def _add_from_entities(self, context: ExplanationContext, add) -> None:
        if self._db_entities is None:
            return
        entities = self._db_entities.list_all_by_project(context.project_id)[:5]
        for entity in entities:
            add("Model", entity.source_file or entity.entity_name, "db_entities")
            add("Table", entity.entity_name, "db_entities")

    def _add_from_explanations(self, explanations: list[ProjectExplanation], add) -> None:
        for explanation in explanations:
            if explanation.section_type == ExplanationSectionType.STRUCTURE:
                continue
            text = " ".join(
                part
                for part in (
                    explanation.simple_explanation,
                    explanation.viva_explanation or "",
                    explanation.industry_explanation or "",
                )
                if part
            )
            for canonical in CANONICAL_TERMS:
                if re.search(rf"\b{re.escape(canonical)}\b", text, re.IGNORECASE):
                    add(
                        canonical,
                        f"Mentioned in {explanation.title} section.",
                        "explanations",
                    )

    @staticmethod
    def _has_rest_api(context: ExplanationContext) -> bool:
        return (
            "get /" in context.api_endpoints_text.lower()
            or "post /" in context.api_endpoints_text.lower()
        )


def build_term_definition(evidence: TermEvidence) -> TermDefinition | None:
    key = _normalize_term_key(evidence.term)
    if key in CANONICAL_TERMS:
        return CANONICAL_TERMS[key]
    return TermDefinition(
        term=evidence.term,
        simple_meaning=f"{evidence.term} appears in this project's codebase.",
        technical_meaning=(
            f"Project-specific identifier or concept named '{evidence.term}' found during "
            "static analysis."
        ),
        example=f"See {evidence.used_where}",
        difficulty_level=DifficultyLevel.INTERMEDIATE,
        category="general",
    )


def _normalize_term_key(term: str) -> str:
    for key, definition in CANONICAL_TERMS.items():
        if definition.term.lower() == term.lower():
            return key
    return term.strip()


def _is_project_specific_term(term: str) -> bool:
    if term in CANONICAL_TERMS:
        return False
    if len(term) < 3 or len(term) > 40:
        return False
    return bool(_PROJECT_WORD.fullmatch(term))
