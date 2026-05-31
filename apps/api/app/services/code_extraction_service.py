"""Safe ZIP archive extraction with zip-slip protection and ignore rules."""

from __future__ import annotations

import zipfile
from dataclasses import dataclass, field
from pathlib import Path

from app.core.exceptions import UploadValidationError, ZipCorruptedError, ZipSlipError
from app.core.logging import get_logger
from app.parsers.file_rules import (
    is_binary_extension,
    is_dangerous_extension,
    path_has_ignored_dir,
)
from app.parsers.zip_security import resolve_member_destination, validate_zip_member_path

logger = get_logger(__name__)


@dataclass
class ExtractionResult:
    total_files_detected: int = 0
    extracted_files_count: int = 0
    ignored_files_count: int = 0
    dangerous_files_count: int = 0
    extracted_paths: list[str] = field(default_factory=list)
    ignored_reasons: dict[str, str] = field(default_factory=dict)


class CodeExtractionService:
    """Extracts ZIP archives safely without executing uploaded code."""

    def __init__(
        self,
        *,
        max_file_bytes: int,
        max_file_count: int = 10_000,
        max_total_bytes: int = 500 * 1024 * 1024,
        max_compression_ratio: float = 200.0,
    ) -> None:
        self.max_file_bytes = max_file_bytes
        self.max_file_count = max_file_count
        self.max_total_bytes = max_total_bytes
        self.max_compression_ratio = max_compression_ratio

    def extract(self, zip_path: Path, extraction_root: Path) -> ExtractionResult:
        """
        Extract archive members into extraction_root.

        Skips directories, symlinks, ignored folders, binary/dangerous files, and oversized files.
        Raises ZipCorruptedError for invalid archives and ZipSlipError for unsafe paths.
        """
        if not zip_path.is_file():
            raise ZipCorruptedError(f"ZIP file not found: {zip_path}")

        extraction_root.mkdir(parents=True, exist_ok=True)
        result = ExtractionResult()

        try:
            with zipfile.ZipFile(zip_path, "r") as archive:
                file_members = [info for info in archive.infolist() if not info.is_dir()]
                if len(file_members) > self.max_file_count:
                    raise UploadValidationError(
                        f"Archive contains too many files (max {self.max_file_count})",
                    )

                total_uncompressed = sum(info.file_size for info in file_members)
                if total_uncompressed > self.max_total_bytes:
                    raise UploadValidationError(
                        "Archive uncompressed size exceeds the allowed limit",
                    )

                for info in file_members:
                    result.total_files_detected += 1
                    skip_reason = self._skip_reason(info)
                    if skip_reason:
                        result.ignored_files_count += 1
                        result.ignored_reasons[info.filename] = skip_reason
                        if skip_reason == "dangerous_file":
                            result.dangerous_files_count += 1
                        continue

                    try:
                        safe_path = validate_zip_member_path(info.filename)
                    except ZipSlipError:
                        raise
                    except Exception as exc:
                        result.ignored_files_count += 1
                        result.ignored_reasons[info.filename] = f"invalid_path: {exc}"
                        continue

                    dest_path = resolve_member_destination(extraction_root, safe_path)
                    dest_path.parent.mkdir(parents=True, exist_ok=True)

                    try:
                        with archive.open(info, "r") as src, dest_path.open("wb") as dest:
                            written = 0
                            too_large = False
                            while True:
                                chunk = src.read(65536)
                                if not chunk:
                                    break
                                written += len(chunk)
                                if written > self.max_file_bytes:
                                    dest_path.unlink(missing_ok=True)
                                    result.ignored_files_count += 1
                                    result.ignored_reasons[info.filename] = "file_too_large"
                                    too_large = True
                                    break
                                dest.write(chunk)
                            if not too_large:
                                result.extracted_files_count += 1
                                result.extracted_paths.append(safe_path)
                    except zipfile.BadZipFile as exc:
                        dest_path.unlink(missing_ok=True)
                        raise ZipCorruptedError("ZIP archive is corrupted or unreadable") from exc

        except zipfile.BadZipFile as exc:
            raise ZipCorruptedError("ZIP archive is corrupted or unreadable") from exc
        except ZipSlipError:
            raise
        except UploadValidationError:
            raise
        except OSError as exc:
            raise ZipCorruptedError(f"Failed to read ZIP archive: {exc}") from exc

        logger.info(
            "zip_extracted",
            zip_path=str(zip_path),
            total=result.total_files_detected,
            extracted=result.extracted_files_count,
            ignored=result.ignored_files_count,
            dangerous=result.dangerous_files_count,
        )
        return result

    def _skip_reason(self, info: zipfile.ZipInfo) -> str | None:
        mode = (info.external_attr >> 16) & 0o170000
        if mode == 0o120000:
            return "symlink"

        if info.compress_size > 0 and info.file_size / info.compress_size > self.max_compression_ratio:
            return "compression_ratio_exceeded"

        try:
            safe_path = validate_zip_member_path(info.filename)
        except ZipSlipError:
            raise
        except Exception:
            return "invalid_path"

        if path_has_ignored_dir(safe_path):
            return "ignored_directory"

        if is_dangerous_extension(safe_path):
            return "dangerous_file"

        if is_binary_extension(safe_path):
            return "binary_file"

        if info.file_size > self.max_file_bytes:
            return "file_too_large"

        return None
