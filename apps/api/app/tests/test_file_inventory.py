"""Unit tests for file inventory service."""

from __future__ import annotations

from pathlib import Path

from app.services.file_inventory_service import FileInventoryService


def test_inventory_detects_language_and_line_count(tmp_path: Path):
    root = tmp_path / "project"
    src = root / "src"
    src.mkdir(parents=True)
    (src / "main.py").write_text("line1\nline2\nline3\n", encoding="utf-8")

    service = FileInventoryService(max_file_bytes=1024 * 1024)
    records = service.inventory_directory(root)

    assert len(records) == 1
    record = records[0]
    assert record.relative_path == "src/main.py"
    assert record.language == "python"
    assert record.line_count == 3
    assert record.is_ignored is False
    assert len(record.content_hash) == 64


def test_inventory_marks_binary_as_ignored(tmp_path: Path):
    root = tmp_path / "project"
    root.mkdir()
    (root / "image.png").write_bytes(b"\x89PNG\x00\x00")

    service = FileInventoryService(max_file_bytes=1024 * 1024)
    records = service.inventory_directory(root)

    assert len(records) == 1
    assert records[0].is_ignored is True
    assert records[0].line_count is None
