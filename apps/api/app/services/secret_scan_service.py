"""Upload security scan — secret detection and redaction after extraction."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models.enums import ScanStatus
from app.models.project_upload import ProjectUpload
from app.parsers.secret_redaction import scan_directory
from app.repositories.project_child_repository import ProjectUploadRepository

logger = get_logger(__name__)


@dataclass
class UploadSecurityScanResult:
    scan_status: ScanStatus
    secrets_detected_count: int
    secrets_redacted_count: int
    dangerous_files_count: int
    scan_findings: dict[str, int]


class SecretScanService:
    """Scans extracted project trees for secrets and redacts them in place."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.uploads = ProjectUploadRepository(db)

    def scan_extraction(
        self,
        upload: ProjectUpload,
        extraction_root: Path,
        *,
        dangerous_files_count: int = 0,
    ) -> UploadSecurityScanResult:
        self.uploads.update_scan_status(upload, ScanStatus.SCANNING)
        self.db.flush()

        try:
            scan_result = scan_directory(extraction_root)
            scan_status = ScanStatus.FLAGGED if scan_result.has_secrets else ScanStatus.CLEAN
            findings = dict(scan_result.findings_by_category)

            self.uploads.update_scan_result(
                upload,
                scan_status=scan_status,
                secrets_detected_count=scan_result.secrets_detected_count,
                secrets_redacted_count=scan_result.secrets_detected_count,
                dangerous_files_count=dangerous_files_count,
                scan_findings=findings or None,
            )
            self.db.flush()

            logger.info(
                "upload_security_scan_completed",
                upload_id=str(upload.id),
                project_id=str(upload.project_id),
                scan_status=scan_status.value,
                secrets_detected=scan_result.secrets_detected_count,
                dangerous_files=dangerous_files_count,
            )

            return UploadSecurityScanResult(
                scan_status=scan_status,
                secrets_detected_count=scan_result.secrets_detected_count,
                secrets_redacted_count=scan_result.secrets_detected_count,
                dangerous_files_count=dangerous_files_count,
                scan_findings=findings,
            )
        except Exception as exc:
            self.uploads.update_scan_status(upload, ScanStatus.FAILED)
            self.db.flush()
            logger.exception(
                "upload_security_scan_failed",
                upload_id=str(upload.id),
                error_type=type(exc).__name__,
            )
            raise

    def get_latest_scan_summary(self, project_id: uuid.UUID) -> UploadSecurityScanResult | None:
        upload = self.uploads.get_latest_by_project(project_id)
        if upload is None:
            return None
        return UploadSecurityScanResult(
            scan_status=upload.scan_status,
            secrets_detected_count=upload.secrets_detected_count,
            secrets_redacted_count=upload.secrets_redacted_count,
            dangerous_files_count=upload.dangerous_files_count,
            scan_findings=upload.scan_findings or {},
        )
