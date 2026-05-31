"""Types for code chunking."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class FileChunkInput:
    """Source file ready for chunking."""

    file_path: str
    language: str | None
    extension: str | None
    file_role: str | None
    content: str


@dataclass
class ChunkDraft:
    """A prepared chunk before persistence."""

    chunk_index: int
    chunk_text: str
    start_line: int
    end_line: int
    metadata: dict = field(default_factory=dict)


@dataclass
class FileChunkResult:
    """All chunks produced from a single file."""

    file_path: str
    chunks: list[ChunkDraft] = field(default_factory=list)
    skipped: bool = False
    skip_reason: str | None = None
