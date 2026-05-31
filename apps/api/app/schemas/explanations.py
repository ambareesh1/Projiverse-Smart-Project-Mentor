"""Explanation generation API schemas."""

from __future__ import annotations

from app.schemas.common import SchemaBase
from app.schemas.project import ProjectExplanationRead


class GenerateExplanationsResponse(SchemaBase):
    project_id: str
    job_id: str
    sections_generated: list[str]
    explanations: list[ProjectExplanationRead]
