"""Generate and persist Mermaid diagrams for a project."""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.analyzers.mermaid_builders import MermaidDiagramBuilder
from app.core.exceptions import ProjectNotFoundError
from app.core.logging import get_logger
from app.models.project_content import ProjectDiagram
from app.repositories.project_child_repository import (
    ProjectApiEndpointRepository,
    ProjectDatabaseEntityRepository,
    ProjectDiagramRepository,
    ProjectModuleRepository,
)
from app.repositories.project_repository import ProjectRepository
from app.schemas.diagrams import DiagramsResponse
from app.schemas.project import ProjectDiagramRead
from app.services.explanation_context import ExplanationContextBuilder
from app.utils.mermaid_validator import sanitize_mermaid, validate_mermaid

logger = get_logger(__name__)


class ProjectDiagramGeneratorService:
    """Builds validated Mermaid diagrams from grounded project analysis."""

    def __init__(
        self,
        db: Session,
        *,
        context_builder: ExplanationContextBuilder | None = None,
        diagram_builder: MermaidDiagramBuilder | None = None,
    ) -> None:
        self.db = db
        self.context_builder = context_builder or ExplanationContextBuilder(db)
        self.diagram_builder = diagram_builder or MermaidDiagramBuilder(
            api_endpoints=ProjectApiEndpointRepository(db),
            db_entities=ProjectDatabaseEntityRepository(db),
            modules=ProjectModuleRepository(db),
        )
        self.projects = ProjectRepository(db)
        self.diagrams = ProjectDiagramRepository(db)

    def get_diagrams(
        self,
        project_id: uuid.UUID,
        *,
        refresh: bool = False,
    ) -> DiagramsResponse:
        project = self.projects.get_by_id(project_id)
        if project is None:
            raise ProjectNotFoundError(str(project_id))

        if not refresh:
            existing = self.diagrams.list_all_by_project(project_id)
            if existing:
                return self._build_response(project_id, existing, from_cache=True)

        rows = self.generate_and_persist(project_id)
        return self._build_response(project_id, rows, from_cache=False)

    def generate_and_persist(self, project_id: uuid.UUID) -> list[ProjectDiagram]:
        project = self.projects.get_by_id(project_id)
        if project is None:
            raise ProjectNotFoundError(str(project_id))

        context = self.context_builder.build(project_id)
        drafts = self.diagram_builder.build_all(context)
        rows: list[ProjectDiagram] = []

        for draft in drafts:
            code = sanitize_mermaid(draft.mermaid_code)
            valid, error = validate_mermaid(code)
            if not valid:
                logger.warning(
                    "diagram_validation_failed",
                    project_id=str(project_id),
                    diagram_type=draft.diagram_type.value,
                    error=error,
                )
                continue
            rows.append(
                ProjectDiagram(
                    project_id=project_id,
                    diagram_type=draft.diagram_type,
                    title=draft.title,
                    mermaid_code=code,
                    explanation=draft.explanation,
                ),
            )

        self.diagrams.replace_for_project(project_id, rows)
        self.db.commit()
        logger.info(
            "diagrams_persisted",
            project_id=str(project_id),
            count=len(rows),
        )
        return rows

    def list_diagrams(
        self,
        project_id: uuid.UUID,
        *,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[list[ProjectDiagramRead], int]:
        project = self.projects.get_by_id(project_id)
        if project is None:
            raise ProjectNotFoundError(str(project_id))
        items = self.diagrams.list_by_project(project_id, skip=skip, limit=limit)
        total = self.diagrams.count_by_project(project_id)
        return [ProjectDiagramRead.model_validate(item) for item in items], total

    def _build_response(
        self,
        project_id: uuid.UUID,
        rows: list[ProjectDiagram],
        *,
        from_cache: bool,
    ) -> DiagramsResponse:
        return DiagramsResponse(
            project_id=str(project_id),
            diagrams=[ProjectDiagramRead.model_validate(row) for row in rows],
            total=len(rows),
            from_cache=from_cache,
        )
