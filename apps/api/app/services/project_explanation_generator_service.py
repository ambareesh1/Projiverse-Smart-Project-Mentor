"""Generate and persist student-friendly project explanations via LLM."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.ai.explanation_parser import ParsedExplanation, parse_explanation_response
from app.ai.llm_gateway import LLMGateway, ModelType, get_llm_gateway
from app.ai.prompts.explanation_sections import build_section_prompt
from app.core.exceptions import ProjectNotFoundError
from app.core.logging import get_logger
from app.models.enums import ExplanationSectionType, JobStatus, JobType, ProjectStatus, ReviewStatus
from app.models.project_content import ProjectExplanation
from app.models.project_processing_job import ProjectProcessingJob
from app.repositories.project_child_repository import (
    ProjectExplanationRepository,
    ProjectProcessingJobRepository,
)
from app.repositories.project_repository import ProjectRepository
from app.schemas.explanations import GenerateExplanationsResponse
from app.schemas.project import ProjectExplanationRead
from app.services.explanation_context import ExplanationContext, ExplanationContextBuilder
from app.services.explanation_quality_review_service import ExplanationQualityReviewService
from app.services.explanation_section_specs import SECTION_SPECS, SectionSpec

logger = get_logger(__name__)


class ProjectExplanationGeneratorService:
    """
    Generates grounded explanations from project analysis metadata.

    Designed for synchronous execution now; ``run_generation`` can be invoked
    from a background worker later using the same job record.
    """

    def __init__(
        self,
        db: Session,
        *,
        gateway: LLMGateway | None = None,
        context_builder: ExplanationContextBuilder | None = None,
        quality_review: ExplanationQualityReviewService | None = None,
    ) -> None:
        self.db = db
        self.gateway = gateway or get_llm_gateway()
        self.context_builder = context_builder or ExplanationContextBuilder(db)
        self.quality_review = quality_review or ExplanationQualityReviewService(db, gateway=self.gateway)
        self.projects = ProjectRepository(db)
        self.explanations = ProjectExplanationRepository(db)
        self.jobs = ProjectProcessingJobRepository(db)

    def generate_explanations(self, project_id: uuid.UUID) -> GenerateExplanationsResponse:
        project = self.projects.get_by_id(project_id)
        if project is None:
            raise ProjectNotFoundError(str(project_id))

        job = self.jobs.create_job(
            project_id=project_id,
            job_type=JobType.EXPLANATION,
            status=JobStatus.RUNNING,
            current_step="starting",
        )
        job.started_at = datetime.now(UTC)
        self.projects.update_project(project, status=ProjectStatus.PROCESSING)
        self.db.flush()

        try:
            sections, rows = self.run_generation(project_id, job)
            job.status = JobStatus.COMPLETED
            job.current_step = "completed"
            job.progress_percentage = 100
            job.completed_at = datetime.now(UTC)
            self.projects.update_project(project, status=ProjectStatus.COMPLETED)
            self.db.commit()
        except Exception as exc:
            job.status = JobStatus.FAILED
            job.error_message = str(exc)[:2000]
            job.completed_at = datetime.now(UTC)
            self.projects.update_project(project, status=ProjectStatus.FAILED)
            self.db.commit()
            logger.exception("explanation_generation_failed", project_id=str(project_id))
            raise

        logger.info(
            "explanation_generation_completed",
            project_id=str(project_id),
            sections=len(sections),
        )
        return GenerateExplanationsResponse(
            project_id=str(project_id),
            job_id=str(job.id),
            sections_generated=sections,
            explanations=[ProjectExplanationRead.model_validate(row) for row in rows],
        )

    def run_generation(
        self,
        project_id: uuid.UUID,
        job: ProjectProcessingJob,
    ) -> tuple[list[str], list]:
        context = self.context_builder.build(project_id)
        specs = [spec for spec in SECTION_SPECS if self._should_generate(spec, context)]
        generated: list[str] = []
        rows = []

        for index, spec in enumerate(specs, start=1):
            step = f"generating_{spec.section_type.value}"
            job.current_step = step
            job.progress_percentage = int((index - 1) / len(specs) * 100)
            self.db.flush()

            parsed, review = self._generate_and_review_section(spec, context, project_id)
            row = self.explanations.upsert_section(
                project_id=project_id,
                section_type=spec.section_type,
                title=spec.title,
                simple_explanation=parsed.simple_explanation,
                viva_explanation=parsed.viva_explanation,
                industry_explanation=parsed.industry_explanation,
                content_json=parsed.content_json,
                display_order=spec.display_order,
            )
            row.review_status = ReviewStatus.PENDING
            row.ai_confidence = review.quality_score
            self.explanations.update(row)
            generated.append(spec.section_type.value)
            rows.append(row)

        return generated, rows

    def list_explanations(
        self,
        project_id: uuid.UUID,
        *,
        skip: int = 0,
        limit: int = 50,
    ) -> tuple[list[ProjectExplanationRead], int]:
        project = self.projects.get_by_id(project_id)
        if project is None:
            raise ProjectNotFoundError(str(project_id))
        items = self.explanations.list_by_project(project_id, skip=skip, limit=limit)
        total = self.explanations.count_by_project(project_id)
        return [ProjectExplanationRead.model_validate(item) for item in items], total

    def regenerate_section(
        self,
        project_id: uuid.UUID,
        section_type: ExplanationSectionType,
    ) -> ProjectExplanation:
        project = self.projects.get_by_id(project_id)
        if project is None:
            raise ProjectNotFoundError(str(project_id))

        spec = next((item for item in SECTION_SPECS if item.section_type == section_type), None)
        if spec is None:
            raise ProjectNotFoundError(f"Unknown section type: {section_type.value}")

        context = self.context_builder.build(project_id)
        parsed, review = self._generate_and_review_section(spec, context, project_id)
        row = self.explanations.upsert_section(
            project_id=project_id,
            section_type=spec.section_type,
            title=spec.title,
            simple_explanation=parsed.simple_explanation,
            viva_explanation=parsed.viva_explanation,
            industry_explanation=parsed.industry_explanation,
            content_json=parsed.content_json,
            display_order=spec.display_order,
        )
        row.review_status = ReviewStatus.PENDING
        row.ai_confidence = review.quality_score
        self.explanations.update(row)
        if project.review_status == ReviewStatus.APPROVED:
            project.review_status = ReviewStatus.PENDING
            self.projects.update(project)
        self.db.commit()
        self.db.refresh(row)
        return row

    def _should_generate(self, spec: SectionSpec, context: ExplanationContext) -> bool:
        if spec.include_if is None:
            return True
        return spec.include_if(context)

    def _generate_and_review_section(
        self,
        spec: SectionSpec,
        context: ExplanationContext,
        project_id: uuid.UUID,
    ):
        parsed = self._generate_section(spec, context, strict=False)
        review = self.quality_review.review_section(
            parsed,
            spec=spec,
            context=context,
            project_id=project_id,
        )

        if review.should_regenerate:
            logger.info(
                "explanation_section_regenerating",
                section_type=spec.section_type.value,
                quality_score=review.quality_score,
            )
            parsed = self._generate_section(spec, context, strict=True)
            review = self.quality_review.review_section(
                parsed,
                spec=spec,
                context=context,
                project_id=project_id,
            )

        parsed = self.quality_review.enrich_parsed_explanation(parsed, review)
        return parsed, review

    def _generate_section(
        self,
        spec: SectionSpec,
        context: ExplanationContext,
        *,
        strict: bool,
    ) -> ParsedExplanation:
        prompt = build_section_prompt(spec.section_type, context, strict=strict)
        result = self.gateway.generate_text(
            prompt,
            model_type=spec.model_type,
            temperature=0.15 if strict else 0.2,
            max_tokens=3000,
        )
        return parse_explanation_response(
            result.text,
            section_type=spec.section_type.value,
            context=context,
        )
