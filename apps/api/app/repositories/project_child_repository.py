"""Project-scoped child entity repositories."""

from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.enums import (
    ExplanationSectionType,
    JobStatus,
    JobType,
    ScanStatus,
    UploadStatus,
)
from app.models.project_analysis import (
    ProjectApiEndpoint,
    ProjectDatabaseEntity,
    ProjectDependency,
    ProjectModule,
    ProjectRelationship,
)
from app.models.project_content import (
    ProjectAudioAsset,
    ProjectDiagram,
    ProjectExplanation,
    ProjectGlossaryTerm,
    ProjectLearningResource,
)
from app.models.project_file import ProjectFile
from app.models.project_processing_job import ProjectProcessingJob
from app.models.project_question import ProjectCodeChunk, ProjectQuestion
from app.models.project_upload import ProjectUpload
from app.repositories.base import BaseRepository


class ProjectUploadRepository(BaseRepository[ProjectUpload]):
    def __init__(self, db: Session) -> None:
        super().__init__(db, ProjectUpload)

    def list_by_project(self, project_id: uuid.UUID) -> list[ProjectUpload]:
        stmt = select(ProjectUpload).where(ProjectUpload.project_id == project_id)
        return list(self.db.scalars(stmt).all())

    def create_upload(
        self,
        *,
        project_id: uuid.UUID,
        original_file_name: str,
        storage_path: str,
        file_size_bytes: int,
        checksum: str,
        source_url: str | None = None,
        upload_status: UploadStatus = UploadStatus.PENDING,
        scan_status: ScanStatus = ScanStatus.PENDING,
        upload_id: uuid.UUID | None = None,
    ) -> ProjectUpload:
        upload = ProjectUpload(
            id=upload_id or uuid.uuid4(),
            project_id=project_id,
            original_file_name=original_file_name,
            source_url=source_url,
            storage_path=storage_path,
            file_size_bytes=file_size_bytes,
            checksum=checksum,
            upload_status=upload_status,
            scan_status=scan_status,
        )
        return self.create(upload)

    def update_scan_status(self, upload: ProjectUpload, scan_status: ScanStatus) -> ProjectUpload:
        upload.scan_status = scan_status
        return self.update(upload)

    def update_scan_result(
        self,
        upload: ProjectUpload,
        *,
        scan_status: ScanStatus,
        secrets_detected_count: int,
        secrets_redacted_count: int,
        dangerous_files_count: int,
        scan_findings: dict | None = None,
    ) -> ProjectUpload:
        upload.scan_status = scan_status
        upload.secrets_detected_count = secrets_detected_count
        upload.secrets_redacted_count = secrets_redacted_count
        upload.dangerous_files_count = dangerous_files_count
        upload.scan_findings = scan_findings
        return self.update(upload)

    def get_latest_by_project(self, project_id: uuid.UUID) -> ProjectUpload | None:
        uploads = self.list_by_project(project_id)
        if not uploads:
            return None
        return max(uploads, key=lambda item: item.created_at)


class ProjectProcessingJobRepository(BaseRepository[ProjectProcessingJob]):
    def __init__(self, db: Session) -> None:
        super().__init__(db, ProjectProcessingJob)

    def list_by_project(self, project_id: uuid.UUID) -> list[ProjectProcessingJob]:
        stmt = (
            select(ProjectProcessingJob)
            .where(ProjectProcessingJob.project_id == project_id)
            .order_by(ProjectProcessingJob.created_at.desc())
        )
        return list(self.db.scalars(stmt).all())

    def list_by_status(self, status: JobStatus) -> list[ProjectProcessingJob]:
        stmt = select(ProjectProcessingJob).where(ProjectProcessingJob.status == status)
        return list(self.db.scalars(stmt).all())

    def create_job(
        self,
        *,
        project_id: uuid.UUID,
        job_type: JobType,
        status: JobStatus = JobStatus.QUEUED,
        current_step: str | None = None,
    ) -> ProjectProcessingJob:
        job = ProjectProcessingJob(
            project_id=project_id,
            job_type=job_type,
            status=status,
            current_step=current_step,
        )
        return self.create(job)

    def get_latest_by_project(self, project_id: uuid.UUID) -> ProjectProcessingJob | None:
        stmt = (
            select(ProjectProcessingJob)
            .where(ProjectProcessingJob.project_id == project_id)
            .order_by(ProjectProcessingJob.created_at.desc())
            .limit(1)
        )
        return self.db.scalars(stmt).first()

    def get_active_job(self, project_id: uuid.UUID) -> ProjectProcessingJob | None:
        for job in self.list_by_project(project_id):
            if job.status in {JobStatus.QUEUED, JobStatus.RUNNING}:
                return job
        return None

    def update_job_progress(
        self,
        job: ProjectProcessingJob,
        *,
        current_step: str,
        progress_percentage: int,
        status: JobStatus | None = None,
        error_message: str | None = None,
        failure_code: str | None = None,
        retry_count: int | None = None,
        started_at=None,
        completed_at=None,
    ) -> ProjectProcessingJob:
        job.current_step = current_step
        job.progress_percentage = progress_percentage
        if status is not None:
            job.status = status
        if error_message is not None:
            job.error_message = error_message
        if failure_code is not None:
            job.failure_code = failure_code
        if retry_count is not None:
            job.retry_count = retry_count
        if started_at is not None:
            job.started_at = started_at
        if completed_at is not None:
            job.completed_at = completed_at
        return self.update(job)

    def reset_job_for_retry(self, job: ProjectProcessingJob) -> ProjectProcessingJob:
        job.status = JobStatus.QUEUED
        job.current_step = "queued"
        job.error_message = None
        job.failure_code = None
        job.completed_at = None
        job.retry_count += 1
        return self.update(job)


class ProjectFileRepository(BaseRepository[ProjectFile]):
    def __init__(self, db: Session) -> None:
        super().__init__(db, ProjectFile)

    def count_by_project(self, project_id: uuid.UUID) -> int:
        stmt = select(func.count()).select_from(ProjectFile).where(
            ProjectFile.project_id == project_id
        )
        return self.db.scalar(stmt) or 0

    def list_by_project(
        self,
        project_id: uuid.UUID,
        *,
        skip: int = 0,
        limit: int = 20,
    ) -> list[ProjectFile]:
        stmt = (
            select(ProjectFile)
            .where(ProjectFile.project_id == project_id)
            .order_by(ProjectFile.path)
            .offset(skip)
            .limit(limit)
        )
        return list(self.db.scalars(stmt).all())

    def list_all_by_project(self, project_id: uuid.UUID) -> list[ProjectFile]:
        stmt = (
            select(ProjectFile)
            .where(ProjectFile.project_id == project_id, ProjectFile.is_ignored.is_(False))
            .order_by(ProjectFile.path)
        )
        return list(self.db.scalars(stmt).all())

    def get_by_path(self, project_id: uuid.UUID, path: str) -> ProjectFile | None:
        stmt = select(ProjectFile).where(
            ProjectFile.project_id == project_id,
            ProjectFile.path == path,
        )
        return self.db.scalars(stmt).first()

    def bulk_create(self, entities: list[ProjectFile]) -> list[ProjectFile]:
        self.db.add_all(entities)
        self.db.flush()
        return entities


class ProjectExplanationRepository(BaseRepository[ProjectExplanation]):
    def __init__(self, db: Session) -> None:
        super().__init__(db, ProjectExplanation)

    def count_by_project(self, project_id: uuid.UUID) -> int:
        stmt = select(func.count()).select_from(ProjectExplanation).where(
            ProjectExplanation.project_id == project_id
        )
        return self.db.scalar(stmt) or 0

    def list_by_project(
        self,
        project_id: uuid.UUID,
        *,
        skip: int = 0,
        limit: int = 20,
    ) -> list[ProjectExplanation]:
        stmt = (
            select(ProjectExplanation)
            .where(ProjectExplanation.project_id == project_id)
            .order_by(ProjectExplanation.display_order)
            .offset(skip)
            .limit(limit)
        )
        return list(self.db.scalars(stmt).all())

    def list_all_by_project(self, project_id: uuid.UUID) -> list[ProjectExplanation]:
        stmt = (
            select(ProjectExplanation)
            .where(ProjectExplanation.project_id == project_id)
            .order_by(ProjectExplanation.display_order)
        )
        return list(self.db.scalars(stmt).all())

    def get_by_section(
        self,
        project_id: uuid.UUID,
        section_type: ExplanationSectionType,
    ) -> ProjectExplanation | None:
        stmt = select(ProjectExplanation).where(
            ProjectExplanation.project_id == project_id,
            ProjectExplanation.section_type == section_type,
        )
        return self.db.scalars(stmt).first()

    def upsert_section(
        self,
        *,
        project_id: uuid.UUID,
        section_type: ExplanationSectionType,
        title: str,
        simple_explanation: str,
        viva_explanation: str | None = None,
        industry_explanation: str | None = None,
        content_json: dict | None = None,
        display_order: int = 0,
    ) -> ProjectExplanation:
        existing = self.get_by_section(project_id, section_type)
        if existing is None:
            explanation = ProjectExplanation(
                project_id=project_id,
                section_type=section_type,
                title=title,
                simple_explanation=simple_explanation,
                viva_explanation=viva_explanation,
                industry_explanation=industry_explanation,
                content_json=content_json,
                display_order=display_order,
            )
            return self.create(explanation)

        existing.title = title
        existing.simple_explanation = simple_explanation
        existing.viva_explanation = viva_explanation
        existing.industry_explanation = industry_explanation
        existing.content_json = content_json
        existing.display_order = display_order
        return self.update(existing)


class ProjectGlossaryTermRepository(BaseRepository[ProjectGlossaryTerm]):
    def __init__(self, db: Session) -> None:
        super().__init__(db, ProjectGlossaryTerm)

    def count_by_project(self, project_id: uuid.UUID) -> int:
        stmt = select(func.count()).select_from(ProjectGlossaryTerm).where(
            ProjectGlossaryTerm.project_id == project_id
        )
        return self.db.scalar(stmt) or 0

    def list_by_project(
        self,
        project_id: uuid.UUID,
        *,
        skip: int = 0,
        limit: int = 20,
    ) -> list[ProjectGlossaryTerm]:
        stmt = (
            select(ProjectGlossaryTerm)
            .where(ProjectGlossaryTerm.project_id == project_id)
            .order_by(ProjectGlossaryTerm.term)
            .offset(skip)
            .limit(limit)
        )
        return list(self.db.scalars(stmt).all())

    def get_by_term(self, project_id: uuid.UUID, term: str) -> ProjectGlossaryTerm | None:
        stmt = select(ProjectGlossaryTerm).where(
            ProjectGlossaryTerm.project_id == project_id,
            ProjectGlossaryTerm.term == term,
        )
        return self.db.scalars(stmt).first()

    def list_all_by_project(self, project_id: uuid.UUID) -> list[ProjectGlossaryTerm]:
        stmt = (
            select(ProjectGlossaryTerm)
            .where(ProjectGlossaryTerm.project_id == project_id)
            .order_by(ProjectGlossaryTerm.term)
        )
        return list(self.db.scalars(stmt).all())

    def delete_by_project(self, project_id: uuid.UUID) -> None:
        for item in self.list_all_by_project(project_id):
            self.delete(item)

    def replace_for_project(
        self,
        project_id: uuid.UUID,
        entities: list[ProjectGlossaryTerm],
    ) -> None:
        self.delete_by_project(project_id)
        if entities:
            self.db.add_all(entities)
            self.db.flush()


class ProjectQuestionRepository(BaseRepository[ProjectQuestion]):
    def __init__(self, db: Session) -> None:
        super().__init__(db, ProjectQuestion)

    def list_by_project(self, project_id: uuid.UUID) -> list[ProjectQuestion]:
        stmt = (
            select(ProjectQuestion)
            .where(ProjectQuestion.project_id == project_id)
            .order_by(ProjectQuestion.created_at.desc())
        )
        return list(self.db.scalars(stmt).all())

    def create_question(
        self,
        *,
        project_id: uuid.UUID,
        user_id: uuid.UUID,
        question: str,
    ) -> ProjectQuestion:
        row = ProjectQuestion(
            project_id=project_id,
            user_id=user_id,
            question=question,
        )
        return self.create(row)

    def save_answer(
        self,
        row: ProjectQuestion,
        *,
        answer: str,
        answer_json: dict,
    ) -> ProjectQuestion:
        row.answer = answer
        row.answer_json = answer_json
        return self.update(row)


# Thin wrappers for remaining entities — extend with domain queries as needed.


class ProjectModuleRepository(BaseRepository[ProjectModule]):
    def __init__(self, db: Session) -> None:
        super().__init__(db, ProjectModule)

    def count_by_project(self, project_id: uuid.UUID) -> int:
        stmt = select(func.count()).select_from(ProjectModule).where(
            ProjectModule.project_id == project_id
        )
        return self.db.scalar(stmt) or 0

    def list_by_project(
        self,
        project_id: uuid.UUID,
        *,
        skip: int = 0,
        limit: int = 20,
    ) -> list[ProjectModule]:
        stmt = (
            select(ProjectModule)
            .where(ProjectModule.project_id == project_id)
            .order_by(ProjectModule.name)
            .offset(skip)
            .limit(limit)
        )
        return list(self.db.scalars(stmt).all())

    def list_all_by_project(self, project_id: uuid.UUID) -> list[ProjectModule]:
        stmt = (
            select(ProjectModule)
            .where(ProjectModule.project_id == project_id)
            .order_by(ProjectModule.name)
        )
        return list(self.db.scalars(stmt).all())

    def delete_by_project(self, project_id: uuid.UUID) -> None:
        for module in self.list_all_by_project(project_id):
            self.delete(module)

    def replace_for_project(self, project_id: uuid.UUID, entities: list[ProjectModule]) -> None:
        self.delete_by_project(project_id)
        if entities:
            self.db.add_all(entities)
            self.db.flush()


class ProjectDependencyRepository(BaseRepository[ProjectDependency]):
    def __init__(self, db: Session) -> None:
        super().__init__(db, ProjectDependency)


class ProjectApiEndpointRepository(BaseRepository[ProjectApiEndpoint]):
    def __init__(self, db: Session) -> None:
        super().__init__(db, ProjectApiEndpoint)

    def list_all_by_project(self, project_id: uuid.UUID) -> list[ProjectApiEndpoint]:
        stmt = (
            select(ProjectApiEndpoint)
            .where(ProjectApiEndpoint.project_id == project_id)
            .order_by(ProjectApiEndpoint.path)
        )
        return list(self.db.scalars(stmt).all())

    def delete_by_project(self, project_id: uuid.UUID) -> None:
        for item in self.list_all_by_project(project_id):
            self.delete(item)

    def replace_for_project(
        self,
        project_id: uuid.UUID,
        entities: list[ProjectApiEndpoint],
    ) -> None:
        self.delete_by_project(project_id)
        if entities:
            self.db.add_all(entities)
            self.db.flush()


class ProjectDatabaseEntityRepository(BaseRepository[ProjectDatabaseEntity]):
    def __init__(self, db: Session) -> None:
        super().__init__(db, ProjectDatabaseEntity)

    def list_all_by_project(self, project_id: uuid.UUID) -> list[ProjectDatabaseEntity]:
        stmt = (
            select(ProjectDatabaseEntity)
            .where(ProjectDatabaseEntity.project_id == project_id)
            .order_by(ProjectDatabaseEntity.entity_name)
        )
        return list(self.db.scalars(stmt).all())

    def delete_by_project(self, project_id: uuid.UUID) -> None:
        for item in self.list_all_by_project(project_id):
            self.delete(item)

    def replace_for_project(
        self,
        project_id: uuid.UUID,
        entities: list[ProjectDatabaseEntity],
    ) -> None:
        self.delete_by_project(project_id)
        if entities:
            self.db.add_all(entities)
            self.db.flush()


class ProjectRelationshipRepository(BaseRepository[ProjectRelationship]):
    def __init__(self, db: Session) -> None:
        super().__init__(db, ProjectRelationship)

    def list_all_by_project(self, project_id: uuid.UUID) -> list[ProjectRelationship]:
        stmt = (
            select(ProjectRelationship)
            .where(ProjectRelationship.project_id == project_id)
            .order_by(ProjectRelationship.source_name)
        )
        return list(self.db.scalars(stmt).all())

    def delete_by_project(self, project_id: uuid.UUID) -> None:
        for item in self.list_all_by_project(project_id):
            self.delete(item)

    def replace_for_project(
        self,
        project_id: uuid.UUID,
        entities: list[ProjectRelationship],
    ) -> None:
        self.delete_by_project(project_id)
        if entities:
            self.db.add_all(entities)
            self.db.flush()


class ProjectDiagramRepository(BaseRepository[ProjectDiagram]):
    def __init__(self, db: Session) -> None:
        super().__init__(db, ProjectDiagram)

    def count_by_project(self, project_id: uuid.UUID) -> int:
        stmt = select(func.count()).select_from(ProjectDiagram).where(
            ProjectDiagram.project_id == project_id
        )
        return self.db.scalar(stmt) or 0

    def list_by_project(
        self,
        project_id: uuid.UUID,
        *,
        skip: int = 0,
        limit: int = 20,
    ) -> list[ProjectDiagram]:
        stmt = (
            select(ProjectDiagram)
            .where(ProjectDiagram.project_id == project_id)
            .order_by(ProjectDiagram.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(self.db.scalars(stmt).all())

    def list_all_by_project(self, project_id: uuid.UUID) -> list[ProjectDiagram]:
        stmt = (
            select(ProjectDiagram)
            .where(ProjectDiagram.project_id == project_id)
            .order_by(ProjectDiagram.created_at.desc())
        )
        return list(self.db.scalars(stmt).all())

    def delete_by_project(self, project_id: uuid.UUID) -> None:
        for item in self.list_all_by_project(project_id):
            self.delete(item)

    def replace_for_project(
        self,
        project_id: uuid.UUID,
        entities: list[ProjectDiagram],
    ) -> None:
        self.delete_by_project(project_id)
        if entities:
            self.db.add_all(entities)
            self.db.flush()


class ProjectLearningResourceRepository(BaseRepository[ProjectLearningResource]):
    def __init__(self, db: Session) -> None:
        super().__init__(db, ProjectLearningResource)


class ProjectCodeChunkRepository(BaseRepository[ProjectCodeChunk]):
    def __init__(self, db: Session) -> None:
        super().__init__(db, ProjectCodeChunk)

    def count_by_project(self, project_id: uuid.UUID) -> int:
        stmt = select(func.count()).select_from(ProjectCodeChunk).where(
            ProjectCodeChunk.project_id == project_id
        )
        return self.db.scalar(stmt) or 0

    def list_all_by_project(self, project_id: uuid.UUID) -> list[ProjectCodeChunk]:
        stmt = (
            select(ProjectCodeChunk)
            .where(ProjectCodeChunk.project_id == project_id)
            .order_by(ProjectCodeChunk.file_id, ProjectCodeChunk.chunk_index)
        )
        return list(self.db.scalars(stmt).all())

    def delete_by_project(self, project_id: uuid.UUID) -> None:
        for item in self.list_all_by_project(project_id):
            self.delete(item)

    def replace_for_project(
        self,
        project_id: uuid.UUID,
        entities: list[ProjectCodeChunk],
    ) -> None:
        self.delete_by_project(project_id)
        if entities:
            self.db.add_all(entities)
            self.db.flush()


class ProjectAudioAssetRepository(BaseRepository[ProjectAudioAsset]):
    def __init__(self, db: Session) -> None:
        super().__init__(db, ProjectAudioAsset)

    def find_cached(
        self,
        *,
        explanation_id: uuid.UUID,
        voice_provider: str,
        voice_model: str,
        language: str,
    ) -> ProjectAudioAsset | None:
        stmt = (
            select(ProjectAudioAsset)
            .where(
                ProjectAudioAsset.explanation_id == explanation_id,
                ProjectAudioAsset.voice_provider == voice_provider,
                ProjectAudioAsset.voice_model == voice_model,
                ProjectAudioAsset.language == language,
            )
            .order_by(ProjectAudioAsset.created_at.desc())
            .limit(1)
        )
        return self.db.scalars(stmt).first()
