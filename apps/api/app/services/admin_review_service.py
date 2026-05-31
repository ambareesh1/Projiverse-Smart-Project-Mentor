"""Admin review service for generated project content."""

from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import ExplanationNotFoundError, NotFoundError, ProjectNotFoundError
from app.core.logging import get_logger
from app.models.enums import ExplanationSectionType, ProjectStatus, ReviewStatus
from app.models.project import Project
from app.models.project_content import ProjectExplanation, ProjectGlossaryTerm
from app.models.user import User
from app.repositories.project_child_repository import (
    ProjectApiEndpointRepository,
    ProjectDatabaseEntityRepository,
    ProjectDiagramRepository,
    ProjectExplanationRepository,
    ProjectGlossaryTermRepository,
    ProjectProcessingJobRepository,
    ProjectRelationshipRepository,
)
from app.repositories.project_repository import ProjectRepository
from app.schemas.admin import (
    AdminExplanationEditRequest,
    AdminExplanationRead,
    AdminGlossaryTermRead,
    AdminHideGlossaryTermResponse,
    AdminProjectListItem,
    AdminProjectReviewDetail,
    AdminRegenerateSectionResponse,
    AdminReviewActionResponse,
    AdminSectionReviewResponse,
    CodeIntelligenceSummaryRead,
    ProcessingJobLogRead,
)
from app.schemas.project import ProjectDiagramRead, ProjectGlossaryTermRead
from app.services.code_intelligence_service import CodeIntelligenceService
from app.services.explanation_section_specs import SECTION_SPECS
from app.services.project_explanation_generator_service import (
    ProjectExplanationGeneratorService,
)
from app.utils.review_confidence import (
    estimate_ai_confidence,
    extract_quality_badge,
    extract_quality_notes,
    extract_quality_score,
    is_low_confidence,
)

logger = get_logger(__name__)


class AdminReviewService:
    def __init__(
        self,
        db: Session,
        *,
        explanation_generator: ProjectExplanationGeneratorService | None = None,
        code_intelligence: CodeIntelligenceService | None = None,
    ) -> None:
        self.db = db
        self.projects = ProjectRepository(db)
        self.explanations = ProjectExplanationRepository(db)
        self.diagrams = ProjectDiagramRepository(db)
        self.glossary = ProjectGlossaryTermRepository(db)
        self.jobs = ProjectProcessingJobRepository(db)
        self.api_endpoints = ProjectApiEndpointRepository(db)
        self.db_entities = ProjectDatabaseEntityRepository(db)
        self.relationships = ProjectRelationshipRepository(db)
        self.explanation_generator = explanation_generator or ProjectExplanationGeneratorService(db)
        self.code_intelligence = code_intelligence or CodeIntelligenceService(db)

    def list_projects(
        self,
        *,
        status: ProjectStatus | None = None,
        review_status: ReviewStatus | None = None,
        tech_stack_query: str | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[list[AdminProjectListItem], int]:
        count_stmt = select(func.count()).select_from(Project)
        stmt = (
            select(
                Project,
                User.name,
                User.email,
                func.count(ProjectExplanation.id).label("sections_count"),
            )
            .join(User, Project.owner_user_id == User.id)
            .outerjoin(ProjectExplanation, ProjectExplanation.project_id == Project.id)
            .group_by(Project.id, User.name, User.email)
            .order_by(Project.created_at.desc())
        )

        if status is not None:
            stmt = stmt.where(Project.status == status)
            count_stmt = count_stmt.where(Project.status == status)
        if review_status is not None:
            stmt = stmt.where(Project.review_status == review_status)
            count_stmt = count_stmt.where(Project.review_status == review_status)
        if tech_stack_query:
            pattern = f"%{tech_stack_query.lower()}%"
            stmt = stmt.where(func.lower(Project.tech_stack_summary.cast(str)).like(pattern))
            count_stmt = count_stmt.where(
                func.lower(Project.tech_stack_summary.cast(str)).like(pattern)
            )

        total = self.db.scalar(count_stmt) or 0
        rows = self.db.execute(stmt.offset(skip).limit(limit)).all()

        items = [
            AdminProjectListItem(
                id=project.id,
                title=project.title,
                owner_name=owner_name,
                owner_email=owner_email,
                status=project.status,
                review_status=project.review_status,
                tech_stack_summary=project.tech_stack_summary,
                sections_count=int(sections_count or 0),
                created_at=project.created_at,
            )
            for project, owner_name, owner_email, sections_count in rows
        ]
        return items, total

    def get_review_detail(self, project_id: uuid.UUID) -> AdminProjectReviewDetail:
        project = self._get_project_with_owner(project_id)
        owner_name, owner_email = self._owner_info(project)

        explanation_rows = self.explanations.list_all_by_project(project_id)
        diagram_rows = self.diagrams.list_all_by_project(project_id)
        glossary_rows = self.glossary.list_all_by_project(project_id)
        job_rows = self.jobs.list_by_project(project_id)

        code_summary = self._build_code_intelligence_summary(project_id)

        return AdminProjectReviewDetail(
            project_id=project.id,
            title=project.title,
            description=project.description,
            status=project.status,
            review_status=project.review_status,
            owner_name=owner_name,
            owner_email=owner_email,
            tech_stack_summary=project.tech_stack_summary,
            explanations=[self._to_admin_explanation(row) for row in explanation_rows],
            diagrams=[ProjectDiagramRead.model_validate(row) for row in diagram_rows],
            glossary=[self._to_admin_glossary(row) for row in glossary_rows],
            code_intelligence=code_summary,
            processing_jobs=[ProcessingJobLogRead.model_validate(row) for row in job_rows],
        )

    def approve_project(self, project_id: uuid.UUID) -> AdminReviewActionResponse:
        project = self._require_project(project_id)
        project.review_status = ReviewStatus.APPROVED
        self.projects.update(project)
        self.db.commit()
        logger.info("admin_project_approved", project_id=str(project_id))
        return AdminReviewActionResponse(
            project_id=project_id,
            review_status=ReviewStatus.APPROVED,
            message="Project approved for publishing.",
        )

    def mark_project_needs_changes(self, project_id: uuid.UUID) -> AdminReviewActionResponse:
        project = self._require_project(project_id)
        project.review_status = ReviewStatus.NEEDS_CHANGES
        self.projects.update(project)
        self.db.commit()
        logger.info("admin_project_needs_changes", project_id=str(project_id))
        return AdminReviewActionResponse(
            project_id=project_id,
            review_status=ReviewStatus.NEEDS_CHANGES,
            message="Project marked as needs changes.",
        )

    def approve_explanation(
        self,
        project_id: uuid.UUID,
        explanation_id: uuid.UUID,
    ) -> AdminSectionReviewResponse:
        explanation = self._require_explanation(project_id, explanation_id)
        explanation.review_status = ReviewStatus.APPROVED
        self.explanations.update(explanation)
        self.db.commit()
        return AdminSectionReviewResponse(
            explanation_id=explanation_id,
            section_type=explanation.section_type,
            review_status=ReviewStatus.APPROVED,
            message="Section approved.",
        )

    def mark_explanation_needs_changes(
        self,
        project_id: uuid.UUID,
        explanation_id: uuid.UUID,
    ) -> AdminSectionReviewResponse:
        explanation = self._require_explanation(project_id, explanation_id)
        explanation.review_status = ReviewStatus.NEEDS_CHANGES
        self.explanations.update(explanation)
        self._sync_project_review_status(project_id)
        self.db.commit()
        return AdminSectionReviewResponse(
            explanation_id=explanation_id,
            section_type=explanation.section_type,
            review_status=ReviewStatus.NEEDS_CHANGES,
            message="Section marked as needs review.",
        )

    def edit_explanation(
        self,
        project_id: uuid.UUID,
        explanation_id: uuid.UUID,
        payload: AdminExplanationEditRequest,
    ) -> AdminExplanationRead:
        explanation = self._require_explanation(project_id, explanation_id)
        if payload.title is not None:
            explanation.title = payload.title
        if payload.simple_explanation is not None:
            explanation.simple_explanation = payload.simple_explanation
        if payload.viva_explanation is not None:
            explanation.viva_explanation = payload.viva_explanation
        if payload.industry_explanation is not None:
            explanation.industry_explanation = payload.industry_explanation
        explanation.review_status = ReviewStatus.PENDING
        explanation.ai_confidence = estimate_ai_confidence(explanation)
        self.explanations.update(explanation)
        self._sync_project_review_status(project_id)
        self.db.commit()
        self.db.refresh(explanation)
        return self._to_admin_explanation(explanation)

    def regenerate_section(
        self,
        project_id: uuid.UUID,
        explanation_id: uuid.UUID,
    ) -> AdminRegenerateSectionResponse:
        explanation = self._require_explanation(project_id, explanation_id)
        row = self.explanation_generator.regenerate_section(
            project_id,
            explanation.section_type,
        )
        return AdminRegenerateSectionResponse(
            explanation=self._to_admin_explanation(row),
            message=f"Regenerated {explanation.section_type.value} section.",
        )

    def hide_glossary_term(
        self,
        project_id: uuid.UUID,
        term_id: uuid.UUID,
    ) -> AdminHideGlossaryTermResponse:
        term = self.glossary.get_by_id(term_id)
        if term is None or term.project_id != project_id:
            raise NotFoundError(f"Glossary term not found: {term_id}", code="GLOSSARY_TERM_NOT_FOUND")
        term.is_hidden = True
        self.glossary.update(term)
        self.db.commit()
        return AdminHideGlossaryTermResponse(
            term_id=term_id,
            is_hidden=True,
            message=f"Hidden glossary term '{term.term}'.",
        )

    def _get_project_with_owner(self, project_id: uuid.UUID) -> Project:
        project = self._require_project(project_id)
        return project

    def _require_project(self, project_id: uuid.UUID) -> Project:
        project = self.projects.get_by_id(project_id)
        if project is None:
            raise ProjectNotFoundError(str(project_id))
        return project

    def _require_explanation(
        self,
        project_id: uuid.UUID,
        explanation_id: uuid.UUID,
    ) -> ProjectExplanation:
        explanation = self.explanations.get_by_id(explanation_id)
        if explanation is None or explanation.project_id != project_id:
            raise ExplanationNotFoundError(str(explanation_id))
        return explanation

    def _owner_info(self, project: Project) -> tuple[str, str]:
        owner = self.db.get(User, project.owner_user_id)
        if owner is None:
            return "Unknown", "unknown@projiverse.dev"
        return owner.name, owner.email

    def _sync_project_review_status(self, project_id: uuid.UUID) -> None:
        project = self._require_project(project_id)
        if project.review_status == ReviewStatus.APPROVED:
            project.review_status = ReviewStatus.NEEDS_CHANGES
            self.projects.update(project)

    def _build_code_intelligence_summary(
        self,
        project_id: uuid.UUID,
    ) -> CodeIntelligenceSummaryRead | None:
        try:
            result = self.code_intelligence.get_intelligence(project_id, refresh=False)
            return CodeIntelligenceSummaryRead(
                summary=result.intelligence.summary,
                api_endpoints_count=len(result.persisted_api_endpoints),
                database_entities_count=len(result.persisted_db_entities),
                relationships_count=len(result.persisted_relationships),
            )
        except Exception:
            api_count = len(self.api_endpoints.list_all_by_project(project_id))
            db_count = len(self.db_entities.list_all_by_project(project_id))
            rel_count = len(self.relationships.list_all_by_project(project_id))
            if api_count == 0 and db_count == 0:
                return None
            return CodeIntelligenceSummaryRead(
                summary=(
                    f"Detected {api_count} API endpoints, {db_count} database entities, "
                    f"and {rel_count} relationships."
                ),
                api_endpoints_count=api_count,
                database_entities_count=db_count,
                relationships_count=rel_count,
            )

    def _to_admin_explanation(self, row: ProjectExplanation) -> AdminExplanationRead:
        confidence = estimate_ai_confidence(row)
        quality_score = extract_quality_score(row)
        return AdminExplanationRead(
            id=row.id,
            created_at=row.created_at,
            updated_at=row.updated_at,
            project_id=row.project_id,
            section_type=row.section_type,
            title=row.title,
            simple_explanation=row.simple_explanation,
            viva_explanation=row.viva_explanation,
            industry_explanation=row.industry_explanation,
            content_json=row.content_json,
            display_order=row.display_order,
            review_status=row.review_status,
            ai_confidence=confidence,
            low_confidence=is_low_confidence(confidence),
            quality_badge=extract_quality_badge(row),
            quality_score=quality_score,
            quality_notes=extract_quality_notes(row),
        )

    def _to_admin_glossary(self, row: ProjectGlossaryTerm) -> AdminGlossaryTermRead:
        base = ProjectGlossaryTermRead.model_validate(row)
        return AdminGlossaryTermRead(**base.model_dump(), is_hidden=row.is_hidden)
