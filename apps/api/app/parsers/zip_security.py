"""Safe ZIP path validation — zip-slip protection."""

from __future__ import annotations

from pathlib import PurePosixPath

from app.core.exceptions import ZipSlipError
from app.parsers.file_rules import normalize_zip_path


def validate_zip_member_path(member_name: str) -> str:
    """
    Validate and normalize a ZIP entry path.

    Raises ZipSlipError when the path escapes the extraction root via traversal,
    absolute paths, or drive prefixes.
    """
    normalized = normalize_zip_path(member_name)

    if not normalized or normalized in (".", "/"):
        raise ZipSlipError(f"Invalid archive entry path: {member_name!r}")

    if normalized.startswith("/"):
        raise ZipSlipError(f"Absolute paths are not allowed: {member_name!r}")

    if PurePosixPath(normalized).is_absolute():
        raise ZipSlipError(f"Absolute paths are not allowed: {member_name!r}")

    # Windows-style drive letter (e.g. C:/evil)
    if len(normalized) >= 2 and normalized[1] == ":":
        raise ZipSlipError(f"Drive-prefixed paths are not allowed: {member_name!r}")

    parts = PurePosixPath(normalized).parts
    if ".." in parts:
        raise ZipSlipError(f"Path traversal is not allowed: {member_name!r}")

    return normalized


def resolve_member_destination(extraction_root, member_path: str):
    """Resolve member path under extraction root; raise ZipSlipError if it escapes."""
    from pathlib import Path

    root = Path(extraction_root).resolve()
    dest = (root / member_path).resolve()
    if not dest.is_relative_to(root):
        raise ZipSlipError(f"Resolved path escapes extraction directory: {member_path!r}")
    return dest
