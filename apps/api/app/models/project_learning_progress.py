"""Future-ready model for persisted learning roadmap progress."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import CreatedAtMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.project import Project
    from app.models.user import User


class ProjectLearningProgress(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """
    Tracks which roadmap steps a user marked as understood.

    Not wired to API yet — localStorage is used on the frontend for now.
    """

    __tablename__ = "project_learning_progress"
    __table_args__ = (
        UniqueConstraint(
            "project_id",
            "user_id",
            "step_key",
            name="uq_project_learning_progress_user_step",
        ),
        Index("ix_project_learning_progress_project_id", "project_id"),
        Index("ix_project_learning_progress_user_id", "user_id"),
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
    step_key: Mapped[str] = mapped_column(String(128), nullable=False)
    understood_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    project: Mapped[Project] = relationship("Project")
    user: Mapped[User] = relationship("User")
