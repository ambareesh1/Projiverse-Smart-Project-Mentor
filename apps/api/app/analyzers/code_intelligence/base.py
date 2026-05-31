"""Language parser protocol — extensible for Tree-sitter later."""

from __future__ import annotations

from typing import Protocol

from app.analyzers.code_intelligence.types import FileIntelligence


class LanguageParser(Protocol):
    def supports(self, *, language: str | None, extension: str | None) -> bool: ...

    def parse(self, file_path: str, content: str) -> FileIntelligence: ...
