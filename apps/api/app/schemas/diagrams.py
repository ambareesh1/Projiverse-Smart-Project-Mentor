"""Diagram generation API schemas."""

from __future__ import annotations

from app.schemas.common import SchemaBase
from app.schemas.project import ProjectDiagramRead


class DiagramsResponse(SchemaBase):
    project_id: str
    diagrams: list[ProjectDiagramRead]
    total: int
    from_cache: bool = False
