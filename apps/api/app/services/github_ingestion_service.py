"""Orchestrates GitHub import — download, extract, index, and queue analysis."""

from __future__ import annotations

import uuid
from dataclasses import dataclass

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
from app.repositories.project_child_repository import (
    ProjectFileRepository,
    ProjectProcessingJobRepository,
    ProjectUploadRepository,
)
from app.repositories.project_repository import ProjectRepository
from app.services.code_extraction_service import CodeExtractionService
from app.services.file_inventory_service import FileInventoryService
from app.services.git_import_service import GitImportService
from app.services.secret_scan_service import SecretScanService
from app.storage import StorageBackend, get_storage

logger = get_logger(__name__)

_UPLOADABLE_STATUSES = {ProjectStatus.DRAFT, ProjectStatus.UPLOADED, ProjectStatus.FAILED}


@dataclass
class GitHubImportResult:
    project_id: uuid.UUID
    upload_id: uuid.UUID
    total_files_detected: int
    ignored_files_count: int
    scan_status: ScanStatus
    secrets_detected_count: int = 0
    secrets_redacted_count: int = 0
    dangerous_files_count: int = 0
    next_step: str = "analysis"


class GitHubIngestionService:
    """Full GitHub import pipeline for API use."""

    def __init__(
        self,
        db: Session,
        *,
        storage: StorageBackend | None = None,
        git_import: GitImportService | None = None,
        extraction_service: CodeExtractionService | None = None,
        inventory_service: FileInventoryService | None = None,
    ) -> None:
        self.db = db
        self.storage = storage or get_storage()
        self.git_import = git_import or GitImportService()
        self.extraction = extraction_service or CodeExtractionService(
            max_file_bytes=settings.max_extracted_file_bytes,
            max_file_count=settings.max_extracted_file_count,
            max_total_bytes=settings.max_extracted_total_bytes,
            max_compression_ratio=settings.max_zip_compression_ratio,
        )
        self.inventory = inventory_service or FileInventoryService(
            max_file_bytes=settings.max_extracted_file_bytes,
        )
        self.secret_scan = SecretScanService(db)
        self.projects = ProjectRepository(db)
        self.uploads = ProjectUploadRepository(db)
        self.files = ProjectFileRepository(db)
        self.jobs = ProjectProcessingJobRepository(db)

    async def import_from_github(
        self,
        project_id: uuid.UUID,
        repo_url: str,
    ) -> GitHubImportResult:
        project = self.projects.get_by_id(project_id)
        if project is None:
            raise ProjectNotFoundError(str(project_id))

        if project.status not in _UPLOADABLE_STATUSES:
            raise ProjectNotUploadableError(
                f"Project status '{project.status}' does not allow GitHub import",
            )

        if project.source_type != ProjectSourceType.GITHUB:
            raise UploadValidationError(
                "Project source_type must be 'github' for GitHub imports",
            )

        download = await self.git_import.download_repository(repo_url)
        upload_id = uuid.uuid4()

        storage_path = await self.git_import.save_archive_to_storage(
            download,
            project_id=project_id,
            upload_id=upload_id,
            storage=self.storage,
        )

        upload = self.uploads.create_upload(
            project_id=project_id,
            original_file_name=download.original_file_name,
            storage_path=storage_path,
            file_size_bytes=download.file_size_bytes,
            checksum=download.checksum,
            source_url=download.source_url,
            upload_status=UploadStatus.STORED,
            upload_id=upload_id,
        )

        self.projects.update_project(project, status=ProjectStatus.UPLOADED)
        self.db.flush()

        zip_path = self.storage.upload_zip_path(project_id, upload_id)
        extract_dir = self.storage.extraction_dir(project_id, upload_id)

        extraction = self.extraction.extract(zip_path, extract_dir)
        scan_summary = self.secret_scan.scan_extraction(
            upload,
            extract_dir,
            dangerous_files_count=extraction.dangerous_files_count,
        )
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
            "github_import_completed",
            project_id=str(project_id),
            upload_id=str(upload_id),
            repo=download.repository.slug,
            total_files=extraction.total_files_detected,
            ignored=extraction.ignored_files_count,
        )

        return GitHubImportResult(
            project_id=project_id,
            upload_id=upload_id,
            total_files_detected=extraction.total_files_detected,
            ignored_files_count=extraction.ignored_files_count,
            scan_status=scan_summary.scan_status,
            secrets_detected_count=scan_summary.secrets_detected_count,
            secrets_redacted_count=scan_summary.secrets_redacted_count,
            dangerous_files_count=scan_summary.dangerous_files_count,
        )
