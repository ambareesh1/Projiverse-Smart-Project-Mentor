"""Processing pipeline API schemas."""

from __future__ import annotations

from app.models.enums import JobStatus
from app.schemas.common import SchemaBase


class ProcessProjectResponse(SchemaBase):
    project_id: str
    job_id: str
    status: JobStatus
    message: str
    already_running: bool = False
    progress_percentage: int = 0
    current_step: str | None = None
    retry_count: int = 0


class RetryJobResponse(SchemaBase):
    project_id: str
    job_id: str
    status: JobStatus
    message: str
    retry_count: int
