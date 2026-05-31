"""Unit tests for safe ZIP extraction and ignore rules."""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

import pytest

from app.core.exceptions import ZipCorruptedError, ZipSlipError
from app.parsers.file_rules import path_has_ignored_dir
from app.parsers.zip_security import validate_zip_member_path
from app.services.code_extraction_service import CodeExtractionService


def _build_zip(entries: dict[str, bytes | str]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, content in entries.items():
            data = content.encode("utf-8") if isinstance(content, str) else content
            archive.writestr(name, data)
    return buffer.getvalue()


@pytest.fixture
def extraction_service() -> CodeExtractionService:
    return CodeExtractionService(max_file_bytes=1024 * 1024)


@pytest.fixture
def extract_root(tmp_path: Path) -> Path:
    root = tmp_path / "extracted"
    root.mkdir()
    return root


class TestZipSecurity:
    def test_rejects_parent_traversal(self):
        with pytest.raises(ZipSlipError):
            validate_zip_member_path("../../etc/passwd")

    def test_rejects_absolute_path(self):
        with pytest.raises(ZipSlipError):
            validate_zip_member_path("/etc/passwd")

    def test_rejects_windows_drive_path(self):
        with pytest.raises(ZipSlipError):
            validate_zip_member_path("C:/Windows/system32/cmd.exe")

    def test_accepts_safe_relative_path(self):
        assert validate_zip_member_path("src/main.py") == "src/main.py"


class TestIgnoreRules:
    @pytest.mark.parametrize(
        "path",
        [
            "node_modules/lodash/index.js",
            "frontend/.next/cache/foo",
            "backend/__pycache__/mod.pyc",
            ".git/config",
            "venv/lib/python3.11/site-packages/pip",
        ],
    )
    def test_ignored_directories(self, path: str):
        assert path_has_ignored_dir(path) is True

    def test_project_source_not_ignored(self):
        assert path_has_ignored_dir("src/components/App.tsx") is False


class TestCodeExtractionService:
    def test_extracts_safe_files(self, extraction_service, extract_root, tmp_path):
        zip_bytes = _build_zip(
            {
                "README.md": "# Hello",
                "src/main.py": "print('hi')\n",
            },
        )
        zip_path = tmp_path / "project.zip"
        zip_path.write_bytes(zip_bytes)

        result = extraction_service.extract(zip_path, extract_root)

        assert result.total_files_detected == 2
        assert result.extracted_files_count == 2
        assert result.ignored_files_count == 0
        assert (extract_root / "README.md").is_file()
        assert (extract_root / "src/main.py").is_file()

    def test_skips_ignored_directories(self, extraction_service, extract_root, tmp_path):
        zip_bytes = _build_zip(
            {
                "src/app.py": "x = 1",
                "node_modules/pkg/index.js": "module.exports = {}",
                ".git/HEAD": "ref: refs/heads/main",
            },
        )
        zip_path = tmp_path / "project.zip"
        zip_path.write_bytes(zip_bytes)

        result = extraction_service.extract(zip_path, extract_root)

        assert result.total_files_detected == 3
        assert result.extracted_files_count == 1
        assert result.ignored_files_count == 2
        assert (extract_root / "src/app.py").is_file()
        assert not (extract_root / "node_modules").exists()

    def test_skips_binary_files(self, extraction_service, extract_root, tmp_path):
        zip_bytes = _build_zip(
            {
                "logo.png": b"\x89PNG\r\n\x1a\n",
                "index.html": "<html></html>",
            },
        )
        zip_path = tmp_path / "project.zip"
        zip_path.write_bytes(zip_bytes)

        result = extraction_service.extract(zip_path, extract_root)

        assert result.extracted_files_count == 1
        assert result.ignored_files_count == 1
        assert (extract_root / "index.html").is_file()
        assert not (extract_root / "logo.png").exists()

    def test_rejects_zip_slip_attack(self, extraction_service, extract_root, tmp_path):
        zip_bytes = _build_zip({"../evil.txt": "bad"})
        zip_path = tmp_path / "evil.zip"
        zip_path.write_bytes(zip_bytes)

        with pytest.raises(ZipSlipError):
            extraction_service.extract(zip_path, extract_root)

    def test_corrupted_zip_raises(self, extraction_service, extract_root, tmp_path):
        zip_path = tmp_path / "bad.zip"
        zip_path.write_bytes(b"not a zip file")

        with pytest.raises(ZipCorruptedError):
            extraction_service.extract(zip_path, extract_root)

    def test_empty_zip_is_valid(self, extraction_service, extract_root, tmp_path):
        zip_bytes = _build_zip({})
        zip_path = tmp_path / "empty.zip"
        zip_path.write_bytes(zip_bytes)

        result = extraction_service.extract(zip_path, extract_root)

        assert result.total_files_detected == 0
        assert result.extracted_files_count == 0

    def test_skips_high_compression_ratio_entry(self, extraction_service):
        info = zipfile.ZipInfo("bomb.txt")
        info.compress_size = 100
        info.file_size = 50_000
        extraction_service.max_compression_ratio = 200
        assert extraction_service._skip_reason(info) == "compression_ratio_exceeded"
