"""Core project model."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Any

from sqlalchemy import Enum, ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import ProjectSourceType, ProjectStatus, ReviewStatus
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.project_analysis import (
        ProjectApiEndpoint,
        ProjectDatabaseEntity,
        ProjectDependency,
        ProjectModule,
        ProjectRelationship,
    )
    from app.models.project_content import (
        ProjectAudioAsset,
        ProjectDiagram,
        ProjectExplanation,
        ProjectGlossaryTerm,
        ProjectLearningResource,
    )
    from app.models.project_file import ProjectFile
    from app.models.project_processing_job import ProjectProcessingJob
    from app.models.project_question import ProjectCodeChunk, ProjectQuestion
    from app.models.project_upload import ProjectUpload
    from app.models.user import User


class Project(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "projects"
    __table_args__ = (
        Index("ix_projects_owner_user_id", "owner_user_id"),
        Index("ix_projects_status", "status"),
        Index("ix_projects_created_at", "created_at"),
    )

    owner_user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_type: Mapped[ProjectSourceType] = mapped_column(
        Enum(
            ProjectSourceType, name="project_source_type", native_enum=True, create_constraint=True
        ),
        nullable=False,
    )
    status: Mapped[ProjectStatus] = mapped_column(
        Enum(ProjectStatus, name="project_status", native_enum=True, create_constraint=True),
        nullable=False,
        default=ProjectStatus.DRAFT,
        index=True,
    )
    tech_stack_summary: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    review_status: Mapped[ReviewStatus] = mapped_column(
        Enum(ReviewStatus, name="review_status", native_enum=True, create_constraint=True),
        nullable=False,
        default=ReviewStatus.PENDING,
        index=True,
    )

    owner: Mapped[User] = relationship("User", back_populates="projects")
    uploads: Mapped[list[ProjectUpload]] = relationship(
        "ProjectUpload",
        back_populates="project",
        cascade="all, delete-orphan",
    )
    processing_jobs: Mapped[list[ProjectProcessingJob]] = relationship(
        "ProjectProcessingJob",
        back_populates="project",
        cascade="all, delete-orphan",
    )
    files: Mapped[list[ProjectFile]] = relationship(
        "ProjectFile",
        back_populates="project",
        cascade="all, delete-orphan",
    )
    modules: Mapped[list[ProjectModule]] = relationship(
        "ProjectModule",
        back_populates="project",
        cascade="all, delete-orphan",
    )
    dependencies: Mapped[list[ProjectDependency]] = relationship(
        "ProjectDependency",
        back_populates="project",
        cascade="all, delete-orphan",
    )
    api_endpoints: Mapped[list[ProjectApiEndpoint]] = relationship(
        "ProjectApiEndpoint",
        back_populates="project",
        cascade="all, delete-orphan",
    )
    database_entities: Mapped[list[ProjectDatabaseEntity]] = relationship(
        "ProjectDatabaseEntity",
        back_populates="project",
        cascade="all, delete-orphan",
    )
    relationships: Mapped[list[ProjectRelationship]] = relationship(
        "ProjectRelationship",
        back_populates="project",
        cascade="all, delete-orphan",
    )
    explanations: Mapped[list[ProjectExplanation]] = relationship(
        "ProjectExplanation",
        back_populates="project",
        cascade="all, delete-orphan",
    )
    diagrams: Mapped[list[ProjectDiagram]] = relationship(
        "ProjectDiagram",
        back_populates="project",
        cascade="all, delete-orphan",
    )
    glossary_terms: Mapped[list[ProjectGlossaryTerm]] = relationship(
        "ProjectGlossaryTerm",
        back_populates="project",
        cascade="all, delete-orphan",
    )
    learning_resources: Mapped[list[ProjectLearningResource]] = relationship(
        "ProjectLearningResource",
        back_populates="project",
        cascade="all, delete-orphan",
    )
    code_chunks: Mapped[list[ProjectCodeChunk]] = relationship(
        "ProjectCodeChunk",
        back_populates="project",
        cascade="all, delete-orphan",
    )
    questions: Mapped[list[ProjectQuestion]] = relationship(
        "ProjectQuestion",
        back_populates="project",
        cascade="all, delete-orphan",
    )
    audio_assets: Mapped[list[ProjectAudioAsset]] = relationship(
        "ProjectAudioAsset",
        back_populates="project",
        cascade="all, delete-orphan",
    )
