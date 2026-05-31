"""Generate project-specific glossary terms and highlight metadata."""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.analyzers.glossary.resource_mapper import map_resource_url
from app.analyzers.glossary.term_extractor import (
    GlossaryTermExtractor,
    build_term_definition,
)
from app.core.exceptions import NotFoundError, ProjectNotFoundError
from app.core.logging import get_logger
from app.models.project_content import ProjectGlossaryTerm
from app.repositories.project_child_repository import (
    ProjectApiEndpointRepository,
    ProjectDatabaseEntityRepository,
    ProjectExplanationRepository,
    ProjectFileRepository,
    ProjectGlossaryTermRepository,
)
from app.repositories.project_repository import ProjectRepository
from app.schemas.glossary import (
    GlossaryResponse,
    HighlightMatchSchema,
    HighlightTermsResponse,
)
from app.schemas.project import ProjectGlossaryTermRead
from app.services.explanation_context import ExplanationContextBuilder
from app.utils.term_highlighter import find_highlight_matches

logger = get_logger(__name__)


class GlossaryGeneratorService:
    """Creates grounded glossary terms and highlight metadata for explanations."""

    def __init__(
        self,
        db: Session,
        *,
        context_builder: ExplanationContextBuilder | None = None,
        term_extractor: GlossaryTermExtractor | None = None,
    ) -> None:
        self.db = db
        self.context_builder = context_builder or ExplanationContextBuilder(db)
        self.term_extractor = term_extractor or GlossaryTermExtractor(
            files=ProjectFileRepository(db),
            api_endpoints=ProjectApiEndpointRepository(db),
            db_entities=ProjectDatabaseEntityRepository(db),
        )
        self.projects = ProjectRepository(db)
        self.glossary = ProjectGlossaryTermRepository(db)
        self.explanations = ProjectExplanationRepository(db)

    def get_glossary(
        self,
        project_id: uuid.UUID,
        *,
        refresh: bool = False,
    ) -> GlossaryResponse:
        project = self.projects.get_by_id(project_id)
        if project is None:
            raise ProjectNotFoundError(str(project_id))

        if not refresh:
            existing = self.glossary.list_all_by_project(project_id)
            if existing:
                return self._build_glossary_response(project_id, existing, from_cache=True)

        rows = self.generate_and_persist(project_id)
        return self._build_glossary_response(project_id, rows, from_cache=False)

    def generate_and_persist(self, project_id: uuid.UUID) -> list[ProjectGlossaryTerm]:
        project = self.projects.get_by_id(project_id)
        if project is None:
            raise ProjectNotFoundError(str(project_id))

        context = self.context_builder.build(project_id)
        explanation_rows = self.explanations.list_all_by_project(project_id)
        evidence_items = self.term_extractor.extract(context, explanation_rows)

        rows: list[ProjectGlossaryTerm] = []
        for evidence in evidence_items:
            definition = build_term_definition(evidence)
            if definition is None:
                continue
            framework_hint = context.tech_stack_summary.frontend.framework
            if definition.category == "backend":
                framework_hint = context.tech_stack_summary.backend.framework

            rows.append(
                ProjectGlossaryTerm(
                    project_id=project_id,
                    term=definition.term,
                    simple_meaning=definition.simple_meaning,
                    technical_meaning=definition.technical_meaning,
                    used_where_in_project=evidence.used_where,
                    example=definition.example,
                    resource_url=map_resource_url(
                        definition.term,
                        category=definition.category,
                        framework_hint=framework_hint,
                    ),
                    difficulty_level=definition.difficulty_level,
                ),
            )

        self.glossary.replace_for_project(project_id, rows)
        self.db.commit()
        logger.info("glossary_persisted", project_id=str(project_id), count=len(rows))
        return rows

    def get_highlight_terms(
        self,
        project_id: uuid.UUID,
        section_id: uuid.UUID,
    ) -> HighlightTermsResponse:
        project = self.projects.get_by_id(project_id)
        if project is None:
            raise ProjectNotFoundError(str(project_id))

        explanation = self.explanations.get_by_id(section_id)
        if explanation is None or explanation.project_id != project_id:
            raise NotFoundError(
                f"Explanation section not found: {section_id}",
                code="EXPLANATION_NOT_FOUND",
            )

        glossary_rows = [
            row for row in self.glossary.list_all_by_project(project_id) if not row.is_hidden
        ]
        if not glossary_rows:
            glossary_rows = self.generate_and_persist(project_id)

        text = explanation.simple_explanation
        matches = find_highlight_matches(text, glossary_rows)

        return HighlightTermsResponse(
            project_id=str(project_id),
            section_id=str(section_id),
            section_type=explanation.section_type.value,
            title=explanation.title,
            text=text,
            matches=[
                HighlightMatchSchema(
                    term_id=match.term_id,
                    term=match.term,
                    start=match.start,
                    end=match.end,
                    simple_meaning=match.simple_meaning,
                    resource_url=match.resource_url,
                )
                for match in matches
            ],
        )

    def _build_glossary_response(
        self,
        project_id: uuid.UUID,
        rows: list[ProjectGlossaryTerm],
        *,
        from_cache: bool,
    ) -> GlossaryResponse:
        visible_rows = [row for row in rows if not row.is_hidden]
        return GlossaryResponse(
            project_id=str(project_id),
            terms=[ProjectGlossaryTermRead.model_validate(row) for row in visible_rows],
            total=len(visible_rows),
            from_cache=from_cache,
        )
