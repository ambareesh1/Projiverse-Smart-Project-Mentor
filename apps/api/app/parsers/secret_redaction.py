"""Scan and redact secrets from text — never expose values in logs or API responses."""

from __future__ import annotations

from pathlib import Path

from app.core.logging import get_logger
from app.parsers.file_rules import is_binary_extension, is_dangerous_extension, path_has_ignored_dir
from app.parsers.secret_patterns import (
    REDACTION_PLACEHOLDER,
    SECRET_PATTERNS,
    SecretScanResult,
)

logger = get_logger(__name__)

_MAX_SCAN_BYTES = 512 * 1024


def scan_text(text: str) -> SecretScanResult:
    """Count secret pattern matches in text without returning matched values."""
    findings: dict[str, int] = {}
    total = 0

    for category, pattern in SECRET_PATTERNS:
        matches = pattern.findall(text)
        if not matches:
            continue
        count = len(matches)
        findings[category] = findings.get(category, 0) + count
        total += count

    return SecretScanResult(
        secrets_detected_count=total,
        findings_by_category=findings,
        files_with_secrets=1 if total else 0,
    )


def redact_secrets(text: str) -> tuple[str, int]:
    """Replace detected secrets with a placeholder. Returns (redacted_text, redaction_count)."""
    redacted = text
    total = 0

    for _category, pattern in SECRET_PATTERNS:
        redacted, count = pattern.subn(REDACTION_PLACEHOLDER, redacted)
        total += count

    return redacted, total


def merge_scan_results(results: list[SecretScanResult]) -> SecretScanResult:
    merged: dict[str, int] = {}
    total = 0
    files_with_secrets = 0

    for result in results:
        total += result.secrets_detected_count
        files_with_secrets += result.files_with_secrets
        for category, count in result.findings_by_category.items():
            merged[category] = merged.get(category, 0) + count

    return SecretScanResult(
        secrets_detected_count=total,
        findings_by_category=merged,
        files_with_secrets=files_with_secrets,
    )


def scan_file_text(relative_path: str, text: str) -> SecretScanResult:
    """Scan a single file's text content."""
    if not text.strip():
        return SecretScanResult()
    return scan_text(text)


def scan_and_redact_file(file_path: Path, relative_path: str) -> SecretScanResult:
    """
    Scan a file on disk and redact secrets in place when found.

    Never logs file contents or matched secret values.
    """
    if path_has_ignored_dir(relative_path):
        return SecretScanResult()
    if is_binary_extension(relative_path) or is_dangerous_extension(relative_path):
        return SecretScanResult()

    try:
        size = file_path.stat().st_size
        if size > _MAX_SCAN_BYTES:
            return SecretScanResult()

        raw = file_path.read_bytes()
        if b"\x00" in raw[:8192]:
            return SecretScanResult()

        text = raw.decode("utf-8", errors="ignore")
    except OSError:
        return SecretScanResult()

    scan_result = scan_text(text)
    if not scan_result.has_secrets:
        return scan_result

    redacted, redaction_count = redact_secrets(text)
    if redaction_count > 0:
        try:
            file_path.write_text(redacted, encoding="utf-8")
        except OSError as exc:
            logger.warning(
                "secret_redaction_write_failed",
                path=relative_path,
                error_type=type(exc).__name__,
            )

    logger.info(
        "secrets_redacted_in_file",
        path=relative_path,
        redaction_count=redaction_count,
        categories=list(scan_result.findings_by_category.keys()),
    )
    return scan_result


def scan_directory(extraction_root: Path) -> SecretScanResult:
    """Scan all text files under extraction_root and redact secrets in place."""
    if not extraction_root.is_dir():
        return SecretScanResult()

    per_file: list[SecretScanResult] = []
    for file_path in sorted(extraction_root.rglob("*")):
        if not file_path.is_file():
            continue
        relative = file_path.relative_to(extraction_root).as_posix()
        per_file.append(scan_and_redact_file(file_path, relative))

    merged = merge_scan_results(per_file)
    if merged.has_secrets:
        logger.info(
            "secret_scan_completed",
            secrets_detected=merged.secrets_detected_count,
            files_with_secrets=merged.files_with_secrets,
            categories=list(merged.findings_by_category.keys()),
        )
    return merged
