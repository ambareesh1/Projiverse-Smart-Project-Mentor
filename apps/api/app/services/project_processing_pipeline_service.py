"""Production-ready end-to-end project processing pipeline."""

from __future__ import annotations

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime

from fastapi import BackgroundTasks
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import (
    AppError,
    PipelineValidationError,
    ProcessingJobError,
    ProjectNotFoundError,
)
from app.core.log_context import bind_job_id, bind_project_id
from app.core.logging import get_logger
from app.db.session import SessionLocal
from app.models.enums import JobStatus, JobType, ProjectStatus, ReviewStatus
from app.models.project_processing_job import ProjectProcessingJob
from app.repositories.project_child_repository import (
    ProjectFileRepository,
    ProjectProcessingJobRepository,
    ProjectUploadRepository,
)
from app.repositories.project_repository import ProjectRepository
from app.schemas.pipeline import ProcessProjectResponse, RetryJobResponse
from app.schemas.project import ProjectProcessingJobRead, ProjectStatusRead
from app.services.code_chunking_service import CodeChunkingService
from app.services.code_intelligence_service import CodeIntelligenceService
from app.services.glossary_generator_service import GlossaryGeneratorService
from app.services.industry_upgrade_service import IndustryUpgradeService
from app.services.learning_roadmap_service import LearningRoadmapService
from app.services.viva_service import VivaPrepService
from app.services.project_diagram_generator_service import ProjectDiagramGeneratorService
from app.services.project_explanation_generator_service import (
    ProjectExplanationGeneratorService,
)
from app.services.structure_service import StructureService
from app.services.tech_stack_service import TechStackService

logger = get_logger(__name__)


@dataclass(frozen=True)
class PipelineStep:
    key: str
    progress: int
    runner: Callable[[uuid.UUID, ProjectProcessingJob], None]


PIPELINE_STEPS: tuple[tuple[str, int], ...] = (
    ("upload_validated", 5),
    ("files_inventoried", 15),
    ("tech_stack_detected", 25),
    ("structure_analyzed", 40),
    ("code_intelligence_completed", 55),
    ("chunks_created", 65),
    ("explanations_generated", 80),
    ("diagrams_generated", 90),
    ("glossary_generated", 95),
    ("completed", 100),
)


class ProjectProcessingPipelineService:
    """
    Orchestrates the full project analysis pipeline.

    Designed for synchronous execution now and Celery/BackgroundTasks dispatch later
    via ``execute_pipeline`` using the same step interface.
    """

    def __init__(
        self,
        db: Session,
        *,
        tech_stack: TechStackService | None = None,
        structure: StructureService | None = None,
        code_intelligence: CodeIntelligenceService | None = None,
        chunking: CodeChunkingService | None = None,
        explanations: ProjectExplanationGeneratorService | None = None,
        diagrams: ProjectDiagramGeneratorService | None = None,
        glossary: GlossaryGeneratorService | None = None,
        learning_roadmap: LearningRoadmapService | None = None,
        viva_prep: VivaPrepService | None = None,
        industry_upgrade: IndustryUpgradeService | None = None,
    ) -> None:
        self.db = db
        self.projects = ProjectRepository(db)
        self.uploads = ProjectUploadRepository(db)
        self.files = ProjectFileRepository(db)
        self.jobs = ProjectProcessingJobRepository(db)

        self.tech_stack = tech_stack or TechStackService(db)
        self.structure = structure or StructureService(db)
        self.code_intelligence = code_intelligence or CodeIntelligenceService(db)
        self.chunking = chunking or CodeChunkingService(db)
        self.explanations = explanations or ProjectExplanationGeneratorService(db)
        self.diagrams = diagrams or ProjectDiagramGeneratorService(db)
        self.glossary = glossary or GlossaryGeneratorService(db)
        self.learning_roadmap = learning_roadmap or LearningRoadmapService(db)
        self.viva_prep = viva_prep or VivaPrepService(db)
        self.industry_upgrade = industry_upgrade or IndustryUpgradeService(db)

    def start_processing(
        self,
        project_id: uuid.UUID,
        *,
        force: bool = False,
        background_tasks: BackgroundTasks | None = None,
        run_inline: bool = False,
    ) -> ProcessProjectResponse:
        project = self.projects.get_by_id(project_id)
        if project is None:
            raise ProjectNotFoundError(str(project_id))

        active_job = self.jobs.get_active_job(project_id)
        if active_job is not None:
            return self._process_response(
                active_job,
                message="Project processing is already in progress",
                already_running=True,
            )

        if project.status == ProjectStatus.COMPLETED and not force:
            latest = self.jobs.get_latest_by_project(project_id)
            if latest is not None and latest.status == JobStatus.COMPLETED:
                return self._process_response(
                    latest,
                    message="Project already processed. Use force=true to re-run.",
                )

        job = self.jobs.create_job(
            project_id=project_id,
            job_type=JobType.FULL_PIPELINE,
            status=JobStatus.QUEUED,
            current_step="queued",
        )
        job.progress_percentage = 0
        self.projects.update_project(project, status=ProjectStatus.PROCESSING)
        self.db.commit()
        self.db.refresh(job)

        if run_inline:
            self.execute_pipeline(project_id, job.id)
            self.db.refresh(job)
            return self._process_response(job, message="Project processing completed")

        if background_tasks is not None:
            background_tasks.add_task(run_pipeline_task, str(project_id), str(job.id))
            return self._process_response(job, message="Project processing started")

        self.execute_pipeline(project_id, job.id)
        self.db.refresh(job)
        return self._process_response(job, message="Project processing completed")

    def retry_failed_job(
        self,
        project_id: uuid.UUID,
        job_id: uuid.UUID,
        *,
        background_tasks: BackgroundTasks | None = None,
        run_inline: bool = False,
    ) -> RetryJobResponse:
        project = self.projects.get_by_id(project_id)
        if project is None:
            raise ProjectNotFoundError(str(project_id))

        job = self.jobs.get_by_id(job_id)
        if job is None or job.project_id != project_id:
            raise ProjectNotFoundError(str(project_id))

        if job.status != JobStatus.FAILED:
            raise ProcessingJobError(
                f"Job {job_id} is not in failed state",
                code="JOB_NOT_RETRYABLE",
                user_message="Only failed jobs can be retried.",
            )

        if job.retry_count >= settings.processing_max_retries:
            raise ProcessingJobError(
                f"Job {job_id} exceeded max retries ({settings.processing_max_retries})",
                code="MAX_RETRIES_EXCEEDED",
                user_message="This job has reached the maximum number of retries.",
                details={"retry_count": job.retry_count, "max_retries": settings.processing_max_retries},
            )

        active_job = self.jobs.get_active_job(project_id)
        if active_job is not None and active_job.id != job_id:
            raise ProcessingJobError(
                "Another processing job is already active",
                code="PROJECT_PROCESSING_IN_PROGRESS",
                user_message="Project processing is already in progress.",
            )

        self.jobs.reset_job_for_retry(job)
        self.projects.update_project(project, status=ProjectStatus.PROCESSING)
        self.db.commit()
        self.db.refresh(job)

        logger.info(
            "pipeline_retry_scheduled",
            project_id=str(project_id),
            job_id=str(job_id),
            retry_count=job.retry_count,
        )

        if run_inline:
            self.execute_pipeline(project_id, job.id)
            self.db.refresh(job)
            return RetryJobResponse(
                project_id=str(project_id),
                job_id=str(job.id),
                status=job.status,
                message="Job retry completed",
                retry_count=job.retry_count,
            )

        if background_tasks is not None:
            background_tasks.add_task(run_pipeline_task, str(project_id), str(job.id))
            return RetryJobResponse(
                project_id=str(project_id),
                job_id=str(job.id),
                status=job.status,
                message="Job retry started",
                retry_count=job.retry_count,
            )

        self.execute_pipeline(project_id, job.id)
        self.db.refresh(job)
        return RetryJobResponse(
            project_id=str(project_id),
            job_id=str(job.id),
            status=job.status,
            message="Job retry completed",
            retry_count=job.retry_count,
        )

    def get_status(self, project_id: uuid.UUID) -> ProjectStatusRead:
        project = self.projects.get_by_id(project_id)
        if project is None:
            raise ProjectNotFoundError(str(project_id))

        latest_job = self.jobs.get_latest_by_project(project_id)
        return ProjectStatusRead(
            project_id=project.id,
            status=project.status,
            latest_job=ProjectProcessingJobRead.model_validate(latest_job)
            if latest_job
            else None,
        )

    def execute_pipeline(self, project_id: uuid.UUID, job_id: uuid.UUID) -> None:
        bind_project_id(project_id)
        bind_job_id(job_id)

        job = self.jobs.get_by_id(job_id)
        project = self.projects.get_by_id(project_id)
        if job is None or project is None or job.project_id != project_id:
            raise ProjectNotFoundError(str(project_id))

        self.jobs.update_job_progress(
            job,
            current_step="starting",
            progress_percentage=0,
            status=JobStatus.RUNNING,
            started_at=datetime.now(UTC),
            error_message=None,
        )
        self.db.commit()

        logger.info("pipeline_started", project_id=str(project_id), job_id=str(job_id))

        try:
            self._validate_upload(project_id, job)
            self._validate_inventory(project_id, job)
            self._run_step(
                job,
                "tech_stack_detected",
                25,
                lambda: self.tech_stack.detect_and_persist(project_id),
            )
            self._run_step(
                job,
                "structure_analyzed",
                40,
                lambda: self.structure.analyze_and_persist(project_id),
            )
            self._run_step(
                job,
                "code_intelligence_completed",
                55,
                lambda: self.code_intelligence.analyze_and_persist(project_id),
            )
            self._run_step(
                job,
                "chunks_created",
                65,
                lambda: self.chunking.chunk_and_persist(project_id),
            )
            self._run_step(
                job,
                "explanations_generated",
                80,
                lambda: self.explanations.run_generation(project_id, job),
            )
            self._run_step(
                job,
                "learning_roadmap_generated",
                85,
                lambda: self.learning_roadmap.generate_and_persist(project_id),
            )
            self._run_step(
                job,
                "viva_prep_generated",
                87,
                lambda: self.viva_prep.generate_and_persist(project_id),
            )
            self._run_step(
                job,
                "industry_upgrade_generated",
                88,
                lambda: self.industry_upgrade.generate_and_persist(project_id),
            )
            self._run_step(
                job,
                "diagrams_generated",
                90,
                lambda: self.diagrams.generate_and_persist(project_id),
            )
            self._run_step(
                job,
                "glossary_generated",
                95,
                lambda: self.glossary.generate_and_persist(project_id),
            )

            self.jobs.update_job_progress(
                job,
                current_step="completed",
                progress_percentage=100,
                status=JobStatus.COMPLETED,
                completed_at=datetime.now(UTC),
            )
            self.projects.update_project(
                project,
                status=ProjectStatus.COMPLETED,
                review_status=ReviewStatus.PENDING,
            )
            self.db.commit()
            logger.info("pipeline_completed", project_id=str(project_id), job_id=str(job_id))
        except Exception as exc:
            self.db.rollback()
            self._mark_failed(project_id, job_id, exc)

    def _validate_upload(self, project_id: uuid.UUID, job: ProjectProcessingJob) -> None:
        uploads = self.uploads.list_by_project(project_id)
        if not uploads:
            raise PipelineValidationError(
                "No uploaded project files found. Upload a ZIP or import from GitHub first.",
            )
        self._update_progress(job, "upload_validated", 5)

    def _validate_inventory(self, project_id: uuid.UUID, job: ProjectProcessingJob) -> None:
        files = self.files.list_all_by_project(project_id)
        if not files:
            raise PipelineValidationError("No project files available for analysis.")
        self._update_progress(job, "files_inventoried", 15)

    def _run_step(
        self,
        job: ProjectProcessingJob,
        step: str,
        progress: int,
        action: Callable[[], object],
    ) -> None:
        self._update_progress(job, step, progress)
        logger.info("pipeline_step_started", job_id=str(job.id), step=step, progress=progress)
        action()
        logger.info("pipeline_step_completed", job_id=str(job.id), step=step, progress=progress)

    def _update_progress(self, job: ProjectProcessingJob, step: str, progress: int) -> None:
        self.jobs.update_job_progress(
            job,
            current_step=step,
            progress_percentage=progress,
            status=JobStatus.RUNNING,
        )
        self.db.commit()

    def _mark_failed(self, project_id: uuid.UUID, job_id: uuid.UUID, exc: Exception) -> None:
        db = SessionLocal()
        try:
            jobs = ProjectProcessingJobRepository(db)
            projects = ProjectRepository(db)
            job = jobs.get_by_id(job_id)
            project = projects.get_by_id(project_id)
            if job is None or project is None:
                return

            safe_message = _safe_error_message(exc)
            failure_code = _failure_code_from_exc(exc)
            jobs.update_job_progress(
                job,
                current_step="failed",
                progress_percentage=job.progress_percentage,
                status=JobStatus.FAILED,
                error_message=safe_message,
                failure_code=failure_code,
                completed_at=datetime.now(UTC),
            )
            projects.update_project(project, status=ProjectStatus.FAILED)
            db.commit()
            logger.exception(
                "pipeline_failed",
                project_id=str(project_id),
                job_id=str(job_id),
                failure_code=failure_code,
                error_type=type(exc).__name__,
                internal_message=str(exc) if not isinstance(exc, AppError) else exc.internal_message,
            )
        finally:
            db.close()

    def _process_response(
        self,
        job: ProjectProcessingJob,
        *,
        message: str,
        already_running: bool = False,
    ) -> ProcessProjectResponse:
        return ProcessProjectResponse(
            project_id=str(job.project_id),
            job_id=str(job.id),
            status=job.status,
            message=message,
            already_running=already_running,
            progress_percentage=job.progress_percentage,
            current_step=job.current_step,
            retry_count=job.retry_count,
        )


def run_pipeline_task(project_id: str, job_id: str) -> None:
    """Background task entrypoint — uses a fresh DB session per run."""
    db = SessionLocal()
    try:
        service = ProjectProcessingPipelineService(db)
        service.execute_pipeline(uuid.UUID(project_id), uuid.UUID(job_id))
    finally:
        db.close()


def _safe_error_message(exc: Exception) -> str:
    if isinstance(exc, AppError):
        return exc.public_message
    return "Project processing failed. Please try again."


def _failure_code_from_exc(exc: Exception) -> str:
    if isinstance(exc, AppError):
        return exc.code
    return ProcessingJobError.code
