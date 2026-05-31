"""ZIP upload orchestration — validate, store, extract, and index project files."""

from __future__ import annotations

import hashlib
import io
import uuid
from dataclasses import dataclass

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import (
    ProjectNotFoundError,
    ProjectNotUploadableError,
    UploadValidationError,
)
from app.core.logging import get_logger
from app.models.enums import JobStatus, JobType, ProjectSourceType, ProjectStatus, ScanStatus, UploadStatus
from app.models.project_file import ProjectFile
from app.models.project_upload import ProjectUpload
from app.parsers.file_rules import is_valid_zip_content
from app.repositories.project_child_repository import (
    ProjectFileRepository,
    ProjectProcessingJobRepository,
    ProjectUploadRepository,
)
from app.repositories.project_repository import ProjectRepository
from app.services.code_extraction_service import CodeExtractionService
from app.services.file_inventory_service import FileInventoryService
from app.services.secret_scan_service import SecretScanService
from app.storage import StorageBackend, get_storage

logger = get_logger(__name__)

_UPLOADABLE_STATUSES = {ProjectStatus.DRAFT, ProjectStatus.UPLOADED, ProjectStatus.FAILED}


@dataclass
class ZipUploadResult:
    project_id: uuid.UUID
    upload_id: uuid.UUID
    total_files_detected: int
    ignored_files_count: int
    scan_status: ScanStatus
    secrets_detected_count: int = 0
    secrets_redacted_count: int = 0
    dangerous_files_count: int = 0
    next_step: str = "analysis"


class UploadService:
    """Handles multipart ZIP uploads for projects."""

    def __init__(
        self,
        db: Session,
        *,
        storage: StorageBackend | None = None,
        extraction_service: CodeExtractionService | None = None,
        inventory_service: FileInventoryService | None = None,
        secret_scan: SecretScanService | None = None,
    ) -> None:
        self.db = db
        self.storage = storage or get_storage()
        self.extraction = extraction_service or CodeExtractionService(
            max_file_bytes=settings.max_extracted_file_bytes,
            max_file_count=settings.max_extracted_file_count,
            max_total_bytes=settings.max_extracted_total_bytes,
            max_compression_ratio=settings.max_zip_compression_ratio,
        )
        self.inventory = inventory_service or FileInventoryService(
            max_file_bytes=settings.max_extracted_file_bytes,
        )
        self.secret_scan = secret_scan or SecretScanService(db)
        self.projects = ProjectRepository(db)
        self.uploads = ProjectUploadRepository(db)
        self.files = ProjectFileRepository(db)
        self.jobs = ProjectProcessingJobRepository(db)

    async def upload_zip(self, project_id: uuid.UUID, upload_file: UploadFile) -> ZipUploadResult:
        project = self.projects.get_by_id(project_id)
        if project is None:
            raise ProjectNotFoundError(str(project_id))

        if project.status not in _UPLOADABLE_STATUSES:
            raise ProjectNotUploadableError(
                f"Project status '{project.status}' does not allow ZIP upload",
            )

        if project.source_type != ProjectSourceType.ZIP:
            raise UploadValidationError("Project source_type must be 'zip' for ZIP uploads")

        original_name, file_bytes = await self._read_and_validate_upload(upload_file)
        checksum = hashlib.sha256(file_bytes).hexdigest()
        upload_id = uuid.uuid4()

        buffer = io.BytesIO(file_bytes)
        storage_path = self.storage.save_upload(
            project_id, upload_id, buffer, filename=original_name,
        )

        upload = self.uploads.create_upload(
            project_id=project_id,
            original_file_name=original_name,
            storage_path=storage_path,
            file_size_bytes=len(file_bytes),
            checksum=checksum,
            upload_status=UploadStatus.STORED,
            upload_id=upload_id,
        )

        self.projects.update_project(project, status=ProjectStatus.UPLOADED)
        self.db.flush()

        zip_path = self.storage.upload_zip_path(project_id, upload_id)
        extract_dir = self.storage.extraction_dir(project_id, upload_id)

        extraction = self.extraction.extract(zip_path, extract_dir)
        scan_summary = self._run_security_scan(upload, extract_dir, extraction.dangerous_files_count)
        inventoried = self.inventory.inventory_directory(extract_dir)

        file_entities = [
            ProjectFile(
                project_id=project_id,
                path=item.relative_path,
                file_name=item.file_name,
                extension=item.extension,
                language=item.language,
                size_bytes=item.size_bytes,
                line_count=item.line_count,
                is_ignored=item.is_ignored,
                content_hash=item.content_hash,
            )
            for item in inventoried
            if not item.is_ignored
        ]
        if file_entities:
            self.files.bulk_create(file_entities)

        self.projects.update_project(project, status=ProjectStatus.PROCESSING)
        self.jobs.create_job(
            project_id=project_id,
            job_type=JobType.INGESTION,
            status=JobStatus.QUEUED,
            current_step="analysis",
        )

        self.db.commit()

        logger.info(
            "zip_upload_completed",
            project_id=str(project_id),
            upload_id=str(upload_id),
            total_files=extraction.total_files_detected,
            ignored=extraction.ignored_files_count,
            secrets_detected=scan_summary.secrets_detected_count,
        )

        return ZipUploadResult(
            project_id=project_id,
            upload_id=upload_id,
            total_files_detected=extraction.total_files_detected,
            ignored_files_count=extraction.ignored_files_count,
            scan_status=scan_summary.scan_status,
            secrets_detected_count=scan_summary.secrets_detected_count,
            secrets_redacted_count=scan_summary.secrets_redacted_count,
            dangerous_files_count=scan_summary.dangerous_files_count,
        )

    def _run_security_scan(
        self,
        upload: ProjectUpload,
        extract_dir,
        dangerous_files_count: int,
    ):
        return self.secret_scan.scan_extraction(
            upload,
            extract_dir,
            dangerous_files_count=dangerous_files_count,
        )

    async def _read_and_validate_upload(self, upload_file: UploadFile) -> tuple[str, bytes]:
        if upload_file.filename is None or not upload_file.filename.strip():
            raise UploadValidationError("No file was uploaded")

        original_name = upload_file.filename.strip()
        if not original_name.lower().endswith(".zip"):
            raise UploadValidationError("Only .zip files are accepted")

        content_type = (upload_file.content_type or "").lower()
        if content_type and content_type not in {
            "application/zip",
            "application/x-zip-compressed",
            "multipart/x-zip",
            "application/octet-stream",
        }:
            raise UploadValidationError("Only ZIP archives are accepted")

        chunks: list[bytes] = []
        total = 0
        max_bytes = settings.max_upload_bytes

        while True:
            chunk = await upload_file.read(1024 * 1024)
            if not chunk:
                break
            total += len(chunk)
            if total > max_bytes:
                raise UploadValidationError(
                    f"File exceeds maximum upload size of {settings.max_upload_size_mb} MB",
                )
            chunks.append(chunk)

        file_bytes = b"".join(chunks)
        if not file_bytes:
            raise UploadValidationError("Uploaded file is empty")

        if not is_valid_zip_content(file_bytes):
            raise UploadValidationError("File is not a valid ZIP archive")

        return original_name, file_bytes
