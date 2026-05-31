"""RAG and Q&A models."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Any

from sqlalchemy import ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import CreatedAtMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.project import Project
    from app.models.project_file import ProjectFile
    from app.models.user import User


class ProjectCodeChunk(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "project_code_chunks"
    __table_args__ = (
        Index("ix_project_code_chunks_project_id", "project_id"),
        Index("ix_project_code_chunks_file_id", "file_id"),
        Index("ix_project_code_chunks_created_at", "created_at"),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    file_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("project_files.id", ondelete="CASCADE"),
        nullable=False,
    )
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    chunk_text: Mapped[str] = mapped_column(Text, nullable=False)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    start_line: Mapped[int | None] = mapped_column(Integer, nullable=True)
    end_line: Mapped[int | None] = mapped_column(Integer, nullable=True)
    embedding_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    chunk_metadata: Mapped[dict[str, Any] | None] = mapped_column(
        "metadata",
        JSONB,
        nullable=True,
    )

    project: Mapped[Project] = relationship("Project", back_populates="code_chunks")
    file: Mapped[ProjectFile] = relationship("ProjectFile", back_populates="code_chunks")


class ProjectQuestion(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "project_questions"
    __table_args__ = (
        Index("ix_project_questions_project_id", "project_id"),
        Index("ix_project_questions_user_id", "user_id"),
        Index("ix_project_questions_created_at", "created_at"),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    question: Mapped[str] = mapped_column(Text, nullable=False)
    answer: Mapped[str | None] = mapped_column(Text, nullable=True)
    answer_json: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)

    project: Mapped[Project] = relationship("Project", back_populates="questions")
    user: Mapped[User] = relationship("User", back_populates="questions")
