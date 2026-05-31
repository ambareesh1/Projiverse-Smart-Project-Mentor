"""Project repository."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.enums import ProjectSourceType, ProjectStatus, ReviewStatus
from app.models.project import Project
from app.repositories.base import BaseRepository


class ProjectRepository(BaseRepository[Project]):
    def __init__(self, db: Session) -> None:
        super().__init__(db, Project)

    def _base_query(
        self,
        *,
        owner_user_id: uuid.UUID | None = None,
        status: ProjectStatus | None = None,
    ):
        stmt = select(Project)
        if owner_user_id is not None:
            stmt = stmt.where(Project.owner_user_id == owner_user_id)
        if status is not None:
            stmt = stmt.where(Project.status == status)
        return stmt

    def count(
        self,
        *,
        owner_user_id: uuid.UUID | None = None,
        status: ProjectStatus | None = None,
    ) -> int:
        stmt = select(func.count()).select_from(Project)
        if owner_user_id is not None:
            stmt = stmt.where(Project.owner_user_id == owner_user_id)
        if status is not None:
            stmt = stmt.where(Project.status == status)
        return self.db.scalar(stmt) or 0

    def list_paginated(
        self,
        *,
        owner_user_id: uuid.UUID | None = None,
        status: ProjectStatus | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> list[Project]:
        stmt = (
            self._base_query(owner_user_id=owner_user_id, status=status)
            .order_by(Project.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(self.db.scalars(stmt).all())

    def list_by_owner(
        self,
        owner_user_id: uuid.UUID,
        *,
        skip: int = 0,
        limit: int = 100,
    ) -> list[Project]:
        return self.list_paginated(owner_user_id=owner_user_id, skip=skip, limit=limit)

    def list_by_status(
        self,
        status: ProjectStatus,
        *,
        skip: int = 0,
        limit: int = 100,
    ) -> list[Project]:
        return self.list_paginated(status=status, skip=skip, limit=limit)

    def create_project(
        self,
        *,
        owner_user_id: uuid.UUID,
        title: str,
        source_type: ProjectSourceType,
        description: str | None = None,
        status: ProjectStatus = ProjectStatus.DRAFT,
        tech_stack_summary: dict[str, Any] | None = None,
    ) -> Project:
        project = Project(
            owner_user_id=owner_user_id,
            title=title,
            description=description,
            source_type=source_type,
            status=status,
            tech_stack_summary=tech_stack_summary,
        )
        return self.create(project)

    def update_project(
        self,
        project: Project,
        *,
        title: str | None = None,
        description: str | None = None,
        status: ProjectStatus | None = None,
        review_status: ReviewStatus | None = None,
        tech_stack_summary: dict[str, Any] | None = None,
    ) -> Project:
        if title is not None:
            project.title = title
        if description is not None:
            project.description = description
        if status is not None:
            project.status = status
        if review_status is not None:
            project.review_status = review_status
        if tech_stack_summary is not None:
            project.tech_stack_summary = tech_stack_summary
        return self.update(project)
