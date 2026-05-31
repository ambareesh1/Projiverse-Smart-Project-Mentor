"""Code chunk schemas."""

from __future__ import annotations

from app.schemas.common import SchemaBase
from app.schemas.project_entities import ProjectCodeChunkRead


class CodeChunksSummarySchema(SchemaBase):
    total_files: int = 0
    chunkable_files: int = 0
    skipped_files: int = 0
    total_chunks: int = 0


class CodeChunksResponse(SchemaBase):
    project_id: str
    chunks: list[ProjectCodeChunkRead]
    summary: CodeChunksSummarySchema
    from_cache: bool = False
