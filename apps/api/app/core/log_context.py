"""Helpers for binding structured log context."""

from __future__ import annotations

import re
import uuid

import structlog

_PROJECT_ID_PATTERN = re.compile(
    r"/projects/(?P<project_id>[0-9a-fA-F-]{36})",
)
_JOB_ID_PATTERN = re.compile(
    r"/jobs/(?P<job_id>[0-9a-fA-F-]{36})",
)


def bind_request_context(*, request_id: str | None = None, path: str | None = None) -> None:
    values: dict[str, str] = {}
    if request_id:
        values["request_id"] = request_id
    if path:
        project_match = _PROJECT_ID_PATTERN.search(path)
        if project_match:
            values["project_id"] = project_match.group("project_id")
        job_match = _JOB_ID_PATTERN.search(path)
        if job_match:
            values["job_id"] = job_match.group("job_id")
    if values:
        structlog.contextvars.bind_contextvars(**values)


def bind_project_id(project_id: uuid.UUID | str) -> None:
    structlog.contextvars.bind_contextvars(project_id=str(project_id))


def bind_job_id(job_id: uuid.UUID | str) -> None:
    structlog.contextvars.bind_contextvars(job_id=str(job_id))


def clear_log_context() -> None:
    structlog.contextvars.clear_contextvars()
