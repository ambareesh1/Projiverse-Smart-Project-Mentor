"""Generated explanation content models."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Any

from sqlalchemy import Boolean, Enum, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import DiagramType, DifficultyLevel, ExplanationSectionType, ResourceType, ReviewStatus
from app.models.mixins import CreatedAtMixin, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.project import Project


class ProjectExplanation(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "project_explanations"
    __table_args__ = (
        Index("ix_project_explanations_project_id", "project_id"),
        Index("ix_project_explanations_section_type", "section_type"),
        Index("ix_project_explanations_created_at", "created_at"),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    section_type: Mapped[ExplanationSectionType] = mapped_column(
        Enum(
            ExplanationSectionType,
            name="explanation_section_type",
            native_enum=True,
            create_constraint=True,
        ),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    simple_explanation: Mapped[str] = mapped_column(Text, nullable=False)
    viva_explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    industry_explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    content_json: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    review_status: Mapped[ReviewStatus] = mapped_column(
        Enum(ReviewStatus, name="review_status", create_type=False),
        nullable=False,
        default=ReviewStatus.PENDING,
    )
    ai_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)

    project: Mapped[Project] = relationship("Project", back_populates="explanations")
    audio_assets: Mapped[list[ProjectAudioAsset]] = relationship(
        "ProjectAudioAsset",
        back_populates="explanation",
    )


class ProjectDiagram(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "project_diagrams"
    __table_args__ = (Index("ix_project_diagrams_project_id", "project_id"),)

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    diagram_type: Mapped[DiagramType] = mapped_column(
        Enum(DiagramType, name="diagram_type", native_enum=True, create_constraint=True),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    mermaid_code: Mapped[str] = mapped_column(Text, nullable=False)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)

    project: Mapped[Project] = relationship("Project", back_populates="diagrams")


class ProjectGlossaryTerm(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "project_glossary_terms"
    __table_args__ = (
        Index("ix_project_glossary_terms_project_id", "project_id"),
        Index("ix_project_glossary_terms_term", "term"),
        Index("ix_project_glossary_terms_created_at", "created_at"),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    term: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    simple_meaning: Mapped[str] = mapped_column(Text, nullable=False)
    technical_meaning: Mapped[str] = mapped_column(Text, nullable=False)
    used_where_in_project: Mapped[str | None] = mapped_column(Text, nullable=True)
    example: Mapped[str | None] = mapped_column(Text, nullable=True)
    resource_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    difficulty_level: Mapped[DifficultyLevel] = mapped_column(
        Enum(DifficultyLevel, name="difficulty_level", native_enum=True, create_constraint=True),
        nullable=False,
        default=DifficultyLevel.BEGINNER,
    )
    is_hidden: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    project: Mapped[Project] = relationship("Project", back_populates="glossary_terms")
    learning_resources: Mapped[list[ProjectLearningResource]] = relationship(
        "ProjectLearningResource",
        back_populates="term",
    )


class ProjectLearningResource(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "project_learning_resources"
    __table_args__ = (Index("ix_project_learning_resources_project_id", "project_id"),)

    project_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=True,
    )
    term_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("project_glossary_terms.id", ondelete="SET NULL"),
        nullable=True,
    )
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    url: Mapped[str] = mapped_column(String(2048), nullable=False)
    resource_type: Mapped[ResourceType] = mapped_column(
        Enum(ResourceType, name="resource_type", native_enum=True, create_constraint=True),
        nullable=False,
    )
    difficulty_level: Mapped[DifficultyLevel] = mapped_column(
        Enum(DifficultyLevel, name="difficulty_level", create_type=False),
        nullable=False,
        default=DifficultyLevel.BEGINNER,
    )

    project: Mapped[Project | None] = relationship("Project", back_populates="learning_resources")
    term: Mapped[ProjectGlossaryTerm | None] = relationship(
        "ProjectGlossaryTerm",
        back_populates="learning_resources",
    )


class ProjectAudioAsset(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "project_audio_assets"
    __table_args__ = (Index("ix_project_audio_assets_project_id", "project_id"),)

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    explanation_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("project_explanations.id", ondelete="SET NULL"),
        nullable=True,
    )
    voice_provider: Mapped[str] = mapped_column(String(64), nullable=False)
    voice_model: Mapped[str] = mapped_column(String(128), nullable=False)
    language: Mapped[str] = mapped_column(String(16), nullable=False, default="en")
    script_text: Mapped[str] = mapped_column(Text, nullable=False)
    audio_url: Mapped[str] = mapped_column(String(2048), nullable=False)
    duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)

    project: Mapped[Project] = relationship("Project", back_populates="audio_assets")
    explanation: Mapped[ProjectExplanation | None] = relationship(
        "ProjectExplanation",
        back_populates="audio_assets",
    )
