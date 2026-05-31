"""Admin review dashboard schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import Field

from app.models.enums import (
    ExplanationSectionType,
    JobStatus,
    JobType,
    ProjectStatus,
    ReviewStatus,
)
from app.schemas.common import CreatedAtReadMixin, SchemaBase, TimestampReadMixin, UUIDReadMixin
from app.schemas.project import ProjectDiagramRead, ProjectExplanationRead, ProjectGlossaryTermRead


class AdminProjectListItem(SchemaBase):
    id: UUID
    title: str
    owner_name: str
    owner_email: str
    status: ProjectStatus
    review_status: ReviewStatus
    tech_stack_summary: dict[str, Any] | None
    sections_count: int
    created_at: datetime


class AdminExplanationRead(ProjectExplanationRead):
    review_status: ReviewStatus
    ai_confidence: float | None
    low_confidence: bool = False
    quality_badge: str | None = None
    quality_score: float | None = None
    quality_notes: list[str] = Field(default_factory=list)


class AdminGlossaryTermRead(ProjectGlossaryTermRead):
    is_hidden: bool = False


class ProcessingJobLogRead(UUIDReadMixin, CreatedAtReadMixin):
    job_type: JobType
    status: JobStatus
    current_step: str | None
    progress_percentage: int
    error_message: str | None
    started_at: datetime | None
    completed_at: datetime | None


class CodeIntelligenceSummaryRead(SchemaBase):
    summary: str
    api_endpoints_count: int
    database_entities_count: int
    relationships_count: int


class AdminProjectReviewDetail(SchemaBase):
    project_id: UUID
    title: str
    description: str | None
    status: ProjectStatus
    review_status: ReviewStatus
    owner_name: str
    owner_email: str
    tech_stack_summary: dict[str, Any] | None
    explanations: list[AdminExplanationRead]
    diagrams: list[ProjectDiagramRead]
    glossary: list[AdminGlossaryTermRead]
    code_intelligence: CodeIntelligenceSummaryRead | None
    processing_jobs: list[ProcessingJobLogRead]


class AdminExplanationEditRequest(SchemaBase):
    title: str | None = Field(default=None, max_length=500)
    simple_explanation: str | None = None
    viva_explanation: str | None = None
    industry_explanation: str | None = None


class AdminReviewActionResponse(SchemaBase):
    project_id: UUID
    review_status: ReviewStatus
    message: str


class AdminSectionReviewResponse(SchemaBase):
    explanation_id: UUID
    section_type: ExplanationSectionType
    review_status: ReviewStatus
    message: str


class AdminRegenerateSectionResponse(SchemaBase):
    explanation: AdminExplanationRead
    message: str


class AdminHideGlossaryTermResponse(SchemaBase):
    term_id: UUID
    is_hidden: bool
    message: str
