"""Project business logic."""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.core.exceptions import ProjectNotFoundError, UserNotFoundError
from app.models.enums import ProjectStatus
from app.repositories.project_child_repository import (
    ProjectDiagramRepository,
    ProjectExplanationRepository,
    ProjectFileRepository,
    ProjectGlossaryTermRepository,
    ProjectModuleRepository,
    ProjectProcessingJobRepository,
)
from app.repositories.project_repository import ProjectRepository
from app.repositories.user_repository import UserRepository
from app.schemas.project import (
    ProjectCreate,
    ProjectDiagramRead,
    ProjectExplanationRead,
    ProjectFileRead,
    ProjectGlossaryTermRead,
    ProjectProcessingJobRead,
    ProjectRead,
    ProjectStatusRead,
)
from app.schemas.project_entities import ProjectModuleRead


class ProjectService:
    """Orchestrates project CRUD and related resource reads."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.projects = ProjectRepository(db)
        self.users = UserRepository(db)
        self.jobs = ProjectProcessingJobRepository(db)
        self.explanations = ProjectExplanationRepository(db)
        self.diagrams = ProjectDiagramRepository(db)
        self.glossary = ProjectGlossaryTermRepository(db)
        self.files = ProjectFileRepository(db)
        self.modules = ProjectModuleRepository(db)

    def _get_project_or_raise(self, project_id: uuid.UUID):
        project = self.projects.get_by_id(project_id)
        if project is None:
            raise ProjectNotFoundError(str(project_id))
        return project

    def create_project(self, payload: ProjectCreate) -> ProjectRead:
        user = self.users.get_by_id(payload.owner_user_id)
        if user is None:
            raise UserNotFoundError(str(payload.owner_user_id))

        project = self.projects.create_project(
            owner_user_id=payload.owner_user_id,
            title=payload.title,
            description=payload.description,
            source_type=payload.source_type,
            status=payload.status,
            tech_stack_summary=payload.tech_stack_summary,
        )
        self.db.commit()
        self.db.refresh(project)
        return ProjectRead.model_validate(project)

    def list_projects(
        self,
        *,
        status: ProjectStatus | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[list[ProjectRead], int]:
        items = self.projects.list_paginated(status=status, skip=skip, limit=limit)
        total = self.projects.count(status=status)
        return [ProjectRead.model_validate(p) for p in items], total

    def get_project(self, project_id: uuid.UUID) -> ProjectRead:
        project = self._get_project_or_raise(project_id)
        return ProjectRead.model_validate(project)

    def delete_project(self, project_id: uuid.UUID) -> None:
        project = self._get_project_or_raise(project_id)
        self.projects.delete(project)
        self.db.commit()

    def get_project_status(self, project_id: uuid.UUID) -> ProjectStatusRead:
        project = self._get_project_or_raise(project_id)
        latest_job = self.jobs.get_latest_by_project(project_id)
        return ProjectStatusRead(
            project_id=project.id,
            status=project.status,
            latest_job=ProjectProcessingJobRead.model_validate(latest_job)
            if latest_job
            else None,
        )

    def list_explanations(
        self,
        project_id: uuid.UUID,
        *,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[list[ProjectExplanationRead], int]:
        self._get_project_or_raise(project_id)
        items = self.explanations.list_by_project(project_id, skip=skip, limit=limit)
        total = self.explanations.count_by_project(project_id)
        return [ProjectExplanationRead.model_validate(e) for e in items], total

    def list_diagrams(
        self,
        project_id: uuid.UUID,
        *,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[list[ProjectDiagramRead], int]:
        self._get_project_or_raise(project_id)
        items = self.diagrams.list_by_project(project_id, skip=skip, limit=limit)
        total = self.diagrams.count_by_project(project_id)
        return [ProjectDiagramRead.model_validate(d) for d in items], total

    def list_glossary(
        self,
        project_id: uuid.UUID,
        *,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[list[ProjectGlossaryTermRead], int]:
        self._get_project_or_raise(project_id)
        items = self.glossary.list_by_project(project_id, skip=skip, limit=limit)
        total = self.glossary.count_by_project(project_id)
        return [ProjectGlossaryTermRead.model_validate(t) for t in items], total

    def list_files(
        self,
        project_id: uuid.UUID,
        *,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[list[ProjectFileRead], int]:
        self._get_project_or_raise(project_id)
        items = self.files.list_by_project(project_id, skip=skip, limit=limit)
        total = self.files.count_by_project(project_id)
        return [ProjectFileRead.model_validate(f) for f in items], total

    def list_modules(
        self,
        project_id: uuid.UUID,
        *,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[list[ProjectModuleRead], int]:
        self._get_project_or_raise(project_id)
        items = self.modules.list_by_project(project_id, skip=skip, limit=limit)
        total = self.modules.count_by_project(project_id)
        return [ProjectModuleRead.model_validate(m) for m in items], total
