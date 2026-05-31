"""Glossary API schemas."""

from __future__ import annotations

from app.schemas.common import SchemaBase
from app.schemas.project import ProjectGlossaryTermRead


class GlossaryResponse(SchemaBase):
    project_id: str
    terms: list[ProjectGlossaryTermRead]
    total: int
    from_cache: bool = False


class HighlightMatchSchema(SchemaBase):
    term_id: str
    term: str
    start: int
    end: int
    simple_meaning: str
    resource_url: str | None = None


class HighlightTermsResponse(SchemaBase):
    project_id: str
    section_id: str
    section_type: str
    title: str
    text: str
    matches: list[HighlightMatchSchema]
