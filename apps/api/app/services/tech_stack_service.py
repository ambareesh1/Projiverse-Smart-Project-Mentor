"""Tech stack detection orchestration — load files, detect, persist, classify roles."""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.analyzers.file_role_classifier import infer_file_role
from app.analyzers.tech_stack_detector_service import (
    DetectionInput,
    ProjectFileRef,
    TechStackDetectorService,
)
from app.core.exceptions import ProjectNotFoundError
from app.core.logging import get_logger
from app.repositories.project_child_repository import ProjectFileRepository, ProjectUploadRepository
from app.repositories.project_repository import ProjectRepository
from app.schemas.tech_stack import TechStackResponse, TechStackSummarySchema
from app.storage import get_storage

logger = get_logger(__name__)


class TechStackService:
    """Runs tech stack detection and persists results on the project."""

    def __init__(
        self,
        db: Session,
        *,
        detector: TechStackDetectorService | None = None,
    ) -> None:
        self.db = db
        self.detector = detector or TechStackDetectorService()
        self.projects = ProjectRepository(db)
        self.files = ProjectFileRepository(db)
        self.uploads = ProjectUploadRepository(db)
        self.storage = get_storage()

    def get_tech_stack(
        self,
        project_id: uuid.UUID,
        *,
        refresh: bool = False,
    ) -> TechStackResponse:
        project = self.projects.get_by_id(project_id)
        if project is None:
            raise ProjectNotFoundError(str(project_id))

        if not refresh and project.tech_stack_summary:
            summary = TechStackSummarySchema.model_validate(project.tech_stack_summary)
            return TechStackResponse(project_id=str(project_id), tech_stack_summary=summary)

        summary = self.detect_and_persist(project_id)
        return TechStackResponse(project_id=str(project_id), tech_stack_summary=summary)

    def detect_and_persist(self, project_id: uuid.UUID) -> TechStackSummarySchema:
        project = self.projects.get_by_id(project_id)
        if project is None:
            raise ProjectNotFoundError(str(project_id))

        file_records = self.files.list_all_by_project(project_id)
        extraction_root = self._latest_extraction_root(project_id)

        detection_input = DetectionInput(
            project_id=str(project_id),
            files=[
                ProjectFileRef(path=f.path, file_name=f.file_name, language=f.language)
                for f in file_records
            ],
            extraction_root=extraction_root,
        )
        summary = self.detector.detect(detection_input)

        self.projects.update_project(project, tech_stack_summary=summary.model_dump())
        self._apply_file_roles(file_records, summary)
        self.db.commit()
        self.db.refresh(project)

        logger.info("tech_stack_persisted", project_id=str(project_id))
        return summary

    def _latest_extraction_root(self, project_id: uuid.UUID):
        uploads = self.uploads.list_by_project(project_id)
        if not uploads:
            return None
        latest = max(uploads, key=lambda item: item.created_at)
        root = self.storage.extraction_dir(project_id, latest.id)
        return root if root.is_dir() else None

    def _apply_file_roles(self, file_records, summary: TechStackSummarySchema) -> None:
        for record in file_records:
            role = infer_file_role(record.path, summary)
            if role is not None and record.file_role != role:
                record.file_role = role
                self.files.update(record)
