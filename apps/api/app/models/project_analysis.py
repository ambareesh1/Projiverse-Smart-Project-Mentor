"""Static analysis result models — modules, dependencies, APIs, DB entities, relationships."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Any

from sqlalchemy import Boolean, Enum, Float, ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import DependencyEcosystem, EntityType, ModuleType, RelationType
from app.models.mixins import CreatedAtMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.project import Project


class ProjectModule(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "project_modules"
    __table_args__ = (Index("ix_project_modules_project_id", "project_id"),)

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    module_type: Mapped[ModuleType] = mapped_column(
        Enum(ModuleType, name="module_type", native_enum=True, create_constraint=True),
        nullable=False,
    )
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    related_files: Mapped[list[Any] | None] = mapped_column(JSONB, nullable=True)

    project: Mapped[Project] = relationship("Project", back_populates="modules")


class ProjectDependency(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "project_dependencies"
    __table_args__ = (Index("ix_project_dependencies_project_id", "project_id"),)

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    ecosystem: Mapped[DependencyEcosystem] = mapped_column(
        Enum(
            DependencyEcosystem,
            name="dependency_ecosystem",
            native_enum=True,
            create_constraint=True,
        ),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    version: Mapped[str | None] = mapped_column(String(128), nullable=True)
    purpose: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_file: Mapped[str | None] = mapped_column(String(2048), nullable=True)

    project: Mapped[Project] = relationship("Project", back_populates="dependencies")


class ProjectApiEndpoint(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "project_api_endpoints"
    __table_args__ = (Index("ix_project_api_endpoints_project_id", "project_id"),)

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    method: Mapped[str] = mapped_column(String(16), nullable=False)
    path: Mapped[str] = mapped_column(String(2048), nullable=False)
    controller_file: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    handler_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    request_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    response_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    auth_required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    project: Mapped[Project] = relationship("Project", back_populates="api_endpoints")


class ProjectDatabaseEntity(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "project_database_entities"
    __table_args__ = (Index("ix_project_database_entities_project_id", "project_id"),)

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    entity_name: Mapped[str] = mapped_column(String(255), nullable=False)
    entity_type: Mapped[EntityType] = mapped_column(
        Enum(EntityType, name="entity_type", native_enum=True, create_constraint=True),
        nullable=False,
    )
    source_file: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    fields: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    relationships: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)

    project: Mapped[Project] = relationship("Project", back_populates="database_entities")


class ProjectRelationship(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "project_relationships"
    __table_args__ = (Index("ix_project_relationships_project_id", "project_id"),)

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    source_type: Mapped[str] = mapped_column(String(64), nullable=False)
    source_name: Mapped[str] = mapped_column(String(512), nullable=False)
    source_file: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    relation_type: Mapped[RelationType] = mapped_column(
        Enum(RelationType, name="relation_type", native_enum=True, create_constraint=True),
        nullable=False,
    )
    target_type: Mapped[str] = mapped_column(String(64), nullable=False)
    target_name: Mapped[str] = mapped_column(String(512), nullable=False)
    target_file: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)

    project: Mapped[Project] = relationship("Project", back_populates="relationships")
