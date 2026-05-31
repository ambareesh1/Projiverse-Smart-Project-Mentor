"""Build file inventory from extracted project tree."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

from app.core.logging import get_logger
from app.parsers.file_rules import (
    detect_language,
    get_extension,
    is_binary_extension,
    is_dangerous_extension,
    path_has_ignored_dir,
)

logger = get_logger(__name__)

_TEXT_SAMPLE_BYTES = 8192


@dataclass
class InventoriedFile:
    relative_path: str
    file_name: str
    extension: str | None
    language: str | None
    size_bytes: int
    line_count: int | None
    content_hash: str
    is_ignored: bool


class FileInventoryService:
    """Scans extracted files and builds metadata for project_files records."""

    def __init__(self, *, max_file_bytes: int) -> None:
        self.max_file_bytes = max_file_bytes

    def inventory_directory(self, extraction_root: Path) -> list[InventoriedFile]:
        """Walk extraction root and build inventory for all files on disk."""
        if not extraction_root.is_dir():
            return []

        records: list[InventoriedFile] = []
        for file_path in sorted(extraction_root.rglob("*")):
            if not file_path.is_file():
                continue

            relative = file_path.relative_to(extraction_root).as_posix()
            records.append(self._inventory_file(file_path, relative))

        logger.info("file_inventory_built", root=str(extraction_root), count=len(records))
        return records

    def _inventory_file(self, file_path: Path, relative_path: str) -> InventoriedFile:
        size_bytes = file_path.stat().st_size
        extension = get_extension(relative_path)
        ignored = self._should_ignore(relative_path, size_bytes, file_path)

        content_hash = self._file_hash(file_path)
        line_count: int | None = None
        language: str | None = None

        if not ignored:
            language = detect_language(relative_path)
            line_count = self._count_lines(file_path)

        return InventoriedFile(
            relative_path=relative_path,
            file_name=file_path.name,
            extension=extension.lstrip(".") if extension else None,
            language=language,
            size_bytes=size_bytes,
            line_count=line_count,
            content_hash=content_hash,
            is_ignored=ignored,
        )

    def _should_ignore(self, relative_path: str, size_bytes: int, file_path: Path) -> bool:
        if path_has_ignored_dir(relative_path):
            return True
        if is_dangerous_extension(relative_path):
            return True
        if is_binary_extension(relative_path):
            return True
        if size_bytes > self.max_file_bytes:
            return True
        return self._looks_binary_file(file_path)

    def _looks_binary_file(self, file_path: Path) -> bool:
        try:
            with file_path.open("rb") as handle:
                sample = handle.read(_TEXT_SAMPLE_BYTES)
            return b"\x00" in sample
        except OSError:
            return True

    @staticmethod
    def _file_hash(file_path: Path) -> str:
        digest = hashlib.sha256()
        with file_path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(65536), b""):
                digest.update(chunk)
        return digest.hexdigest()

    @staticmethod
    def _count_lines(file_path: Path) -> int | None:
        """Count lines without decoding entire file as text."""
        try:
            with file_path.open("rb") as handle:
                data = handle.read()
            if not data:
                return 0
            return data.count(b"\n") + (0 if data.endswith(b"\n") else 1)
        except OSError:
            return None
