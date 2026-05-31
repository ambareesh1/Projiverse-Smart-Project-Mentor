"""Indexed project file model."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, Boolean, Enum, ForeignKey, Index, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import FileRole
from app.models.mixins import CreatedAtMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.project import Project
    from app.models.project_question import ProjectCodeChunk


class ProjectFile(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "project_files"
    __table_args__ = (
        Index("ix_project_files_project_id", "project_id"),
        Index("ix_project_files_path", "path"),
        Index("ix_project_files_created_at", "created_at"),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    path: Mapped[str] = mapped_column(String(2048), nullable=False)
    file_name: Mapped[str] = mapped_column(String(512), nullable=False)
    extension: Mapped[str | None] = mapped_column(String(32), nullable=True)
    language: Mapped[str | None] = mapped_column(String(64), nullable=True)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    line_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_ignored: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    file_role: Mapped[FileRole | None] = mapped_column(
        Enum(FileRole, name="file_role", native_enum=True, create_constraint=True),
        nullable=True,
    )
    content_hash: Mapped[str] = mapped_column(String(128), nullable=False)

    project: Mapped[Project] = relationship("Project", back_populates="files")
    code_chunks: Mapped[list[ProjectCodeChunk]] = relationship(
        "ProjectCodeChunk",
        back_populates="file",
        cascade="all, delete-orphan",
    )
