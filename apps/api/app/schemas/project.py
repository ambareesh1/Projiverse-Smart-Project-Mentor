"""Project and core child entity Pydantic schemas."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import Field

from app.models.enums import (
    DiagramType,
    DifficultyLevel,
    ExplanationSectionType,
    FileRole,
    JobStatus,
    JobType,
    ProjectSourceType,
    ProjectStatus,
    ResourceType,
    ReviewStatus,
    ScanStatus,
    UploadStatus,
)
from app.schemas.common import CreatedAtReadMixin, SchemaBase, TimestampReadMixin, UUIDReadMixin

# --- Project ---


class ProjectCreate(SchemaBase):
    owner_user_id: UUID
    title: str = Field(min_length=1, max_length=500)
    description: str | None = None
    source_type: ProjectSourceType
    status: ProjectStatus = ProjectStatus.DRAFT
    tech_stack_summary: dict[str, Any] | None = None


class ProjectUpdate(SchemaBase):
    title: str | None = Field(default=None, min_length=1, max_length=500)
    description: str | None = None
    status: ProjectStatus | None = None
    review_status: ReviewStatus | None = None
    tech_stack_summary: dict[str, Any] | None = None


class ProjectRead(UUIDReadMixin, TimestampReadMixin):
    owner_user_id: UUID
    title: str
    description: str | None
    source_type: ProjectSourceType
    status: ProjectStatus
    review_status: ReviewStatus = ReviewStatus.PENDING
    tech_stack_summary: dict[str, Any] | None


class ProjectList(SchemaBase):
    items: list[ProjectRead]
    total: int


# --- Upload ---


class ProjectUploadCreate(SchemaBase):
    project_id: UUID
    original_file_name: str = Field(max_length=500)
    storage_path: str = Field(max_length=1024)
    file_size_bytes: int = Field(ge=0)
    checksum: str = Field(max_length=128)
    source_url: str | None = Field(default=None, max_length=2048)
    upload_status: UploadStatus = UploadStatus.PENDING
    scan_status: ScanStatus = ScanStatus.PENDING


class ProjectUploadUpdate(SchemaBase):
    upload_status: UploadStatus | None = None
    scan_status: ScanStatus | None = None
    storage_path: str | None = Field(default=None, max_length=1024)


class ProjectUploadRead(UUIDReadMixin, CreatedAtReadMixin):
    project_id: UUID
    original_file_name: str
    source_url: str | None
    storage_path: str
    file_size_bytes: int
    checksum: str
    upload_status: UploadStatus
    scan_status: ScanStatus
    secrets_detected_count: int = 0
    secrets_redacted_count: int = 0
    dangerous_files_count: int = 0
    scan_findings: dict[str, int] | None = None


class ZipUploadResponse(SchemaBase):
    project_id: UUID
    upload_id: UUID
    total_files_detected: int = Field(ge=0)
    ignored_files_count: int = Field(ge=0)
    scan_status: ScanStatus = ScanStatus.PENDING
    secrets_detected_count: int = Field(default=0, ge=0)
    secrets_redacted_count: int = Field(default=0, ge=0)
    dangerous_files_count: int = Field(default=0, ge=0)
    next_step: str = "analysis"


class GitHubImportRequest(SchemaBase):
    repo_url: str = Field(
        min_length=1,
        max_length=2048,
        description="Public GitHub repository URL (https://github.com/owner/repo)",
        examples=["https://github.com/user/repo"],
    )


GitHubImportResponse = ZipUploadResponse


# --- Processing job ---


class ProjectProcessingJobCreate(SchemaBase):
    project_id: UUID
    job_type: JobType
    status: JobStatus = JobStatus.QUEUED
    current_step: str | None = Field(default=None, max_length=255)


class ProjectProcessingJobUpdate(SchemaBase):
    status: JobStatus | None = None
    current_step: str | None = Field(default=None, max_length=255)
    progress_percentage: int | None = Field(default=None, ge=0, le=100)
    error_message: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None


class ProjectProcessingJobRead(UUIDReadMixin, TimestampReadMixin):
    project_id: UUID
    job_type: JobType
    status: JobStatus
    current_step: str | None
    progress_percentage: int
    error_message: str | None
    failure_code: str | None = None
    retry_count: int = 0
    started_at: datetime | None
    completed_at: datetime | None


class ProjectStatusRead(SchemaBase):
    project_id: UUID
    status: ProjectStatus
    latest_job: ProjectProcessingJobRead | None = None


# --- File ---


class ProjectFileCreate(SchemaBase):
    project_id: UUID
    path: str = Field(max_length=2048)
    file_name: str = Field(max_length=512)
    content_hash: str = Field(max_length=128)
    extension: str | None = Field(default=None, max_length=32)
    language: str | None = Field(default=None, max_length=64)
    size_bytes: int = Field(default=0, ge=0)
    line_count: int | None = Field(default=None, ge=0)
    is_ignored: bool = False
    file_role: FileRole | None = None


class ProjectFileUpdate(SchemaBase):
    language: str | None = Field(default=None, max_length=64)
    line_count: int | None = Field(default=None, ge=0)
    is_ignored: bool | None = None
    file_role: FileRole | None = None


class ProjectFileRead(UUIDReadMixin, CreatedAtReadMixin):
    project_id: UUID
    path: str
    file_name: str
    extension: str | None
    language: str | None
    size_bytes: int
    line_count: int | None
    is_ignored: bool
    file_role: FileRole | None
    content_hash: str


# --- Explanation ---


class ProjectExplanationCreate(SchemaBase):
    project_id: UUID
    section_type: ExplanationSectionType
    title: str = Field(max_length=500)
    simple_explanation: str
    viva_explanation: str | None = None
    industry_explanation: str | None = None
    content_json: dict[str, Any] | None = None
    display_order: int = 0


class ProjectExplanationUpdate(SchemaBase):
    title: str | None = Field(default=None, max_length=500)
    simple_explanation: str | None = None
    viva_explanation: str | None = None
    industry_explanation: str | None = None
    content_json: dict[str, Any] | None = None
    display_order: int | None = None
    review_status: ReviewStatus | None = None


class ProjectExplanationRead(UUIDReadMixin, TimestampReadMixin):
    project_id: UUID
    section_type: ExplanationSectionType
    title: str
    simple_explanation: str
    viva_explanation: str | None
    industry_explanation: str | None
    content_json: dict[str, Any] | None
    display_order: int
    review_status: ReviewStatus = ReviewStatus.PENDING
    ai_confidence: float | None = None


# --- Diagram ---


class ProjectDiagramCreate(SchemaBase):
    project_id: UUID
    diagram_type: DiagramType
    title: str = Field(max_length=500)
    mermaid_code: str
    explanation: str | None = None


class ProjectDiagramRead(UUIDReadMixin, CreatedAtReadMixin):
    project_id: UUID
    diagram_type: DiagramType
    title: str
    mermaid_code: str
    explanation: str | None


# --- Glossary ---


class ProjectGlossaryTermCreate(SchemaBase):
    project_id: UUID
    term: str = Field(max_length=255)
    simple_meaning: str
    technical_meaning: str
    used_where_in_project: str | None = None
    example: str | None = None
    resource_url: str | None = Field(default=None, max_length=2048)
    difficulty_level: DifficultyLevel = DifficultyLevel.BEGINNER


class ProjectGlossaryTermUpdate(SchemaBase):
    simple_meaning: str | None = None
    technical_meaning: str | None = None
    used_where_in_project: str | None = None
    example: str | None = None
    resource_url: str | None = Field(default=None, max_length=2048)
    difficulty_level: DifficultyLevel | None = None


class ProjectGlossaryTermRead(UUIDReadMixin, CreatedAtReadMixin):
    project_id: UUID
    term: str
    simple_meaning: str
    technical_meaning: str
    used_where_in_project: str | None
    example: str | None
    resource_url: str | None
    difficulty_level: DifficultyLevel


# --- Learning resource ---


class ProjectLearningResourceCreate(SchemaBase):
    title: str = Field(max_length=500)
    url: str = Field(max_length=2048)
    resource_type: ResourceType
    difficulty_level: DifficultyLevel = DifficultyLevel.BEGINNER
    project_id: UUID | None = None
    term_id: UUID | None = None


class ProjectLearningResourceRead(UUIDReadMixin, CreatedAtReadMixin):
    project_id: UUID | None
    term_id: UUID | None
    title: str
    url: str
    resource_type: ResourceType
    difficulty_level: DifficultyLevel


# --- Question ---


class ProjectQuestionCreate(SchemaBase):
    project_id: UUID
    user_id: UUID
    question: str


class ProjectQuestionUpdate(SchemaBase):
    answer: str | None = None
    answer_json: dict[str, Any] | None = None


class ProjectQuestionRead(UUIDReadMixin, CreatedAtReadMixin):
    project_id: UUID
    user_id: UUID
    question: str
    answer: str | None
    answer_json: dict[str, Any] | None
