"""Project upload artifact model."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, Enum, ForeignKey, Index, Integer, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import ScanStatus, UploadStatus
from app.models.mixins import CreatedAtMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.project import Project


class ProjectUpload(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "project_uploads"
    __table_args__ = (Index("ix_project_uploads_project_id", "project_id"),)

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    original_file_name: Mapped[str] = mapped_column(String(500), nullable=False)
    source_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    storage_path: Mapped[str] = mapped_column(String(1024), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    checksum: Mapped[str] = mapped_column(String(128), nullable=False)
    upload_status: Mapped[UploadStatus] = mapped_column(
        Enum(UploadStatus, name="upload_status", native_enum=True, create_constraint=True),
        nullable=False,
        default=UploadStatus.PENDING,
    )
    scan_status: Mapped[ScanStatus] = mapped_column(
        Enum(ScanStatus, name="scan_status", native_enum=True, create_constraint=True),
        nullable=False,
        default=ScanStatus.PENDING,
    )
    secrets_detected_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    secrets_redacted_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    dangerous_files_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    scan_findings: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    project: Mapped[Project] = relationship("Project", back_populates="uploads")
