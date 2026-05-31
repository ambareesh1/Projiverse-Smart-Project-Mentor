"""Generate and serve project-specific learning roadmaps."""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.core.exceptions import ProjectNotFoundError
from app.core.logging import get_logger
from app.models.enums import ExplanationSectionType, ReviewStatus
from app.repositories.project_child_repository import ProjectExplanationRepository
from app.repositories.project_repository import ProjectRepository
from app.schemas.learning_roadmap import LearningRoadmapRead, LearningRoadmapStep
from app.services.explanation_context import ExplanationContextBuilder
from app.services.learning_roadmap_builder import RoadmapStepDraft, build_learning_roadmap_steps

logger = get_logger(__name__)

ROADMAP_TITLE = "Your Learning Path"
ROADMAP_DISPLAY_ORDER = 0


class LearningRoadmapService:
    """Builds a guided learning roadmap from detected tech stack and project analysis."""

    def __init__(
        self,
        db: Session,
        *,
        context_builder: ExplanationContextBuilder | None = None,
    ) -> None:
        self.db = db
        self.context_builder = context_builder or ExplanationContextBuilder(db)
        self.projects = ProjectRepository(db)
        self.explanations = ProjectExplanationRepository(db)

    def generate_and_persist(self, project_id: uuid.UUID) -> LearningRoadmapRead:
        project = self.projects.get_by_id(project_id)
        if project is None:
            raise ProjectNotFoundError(str(project_id))

        context = self.context_builder.build(project_id)
        steps = build_learning_roadmap_steps(context)
        introduction = (
            f"This roadmap guides you from zero to understanding '{context.project_title}'. "
            f"Follow the steps in order — each one connects a concept to files in your project. "
            f"Detected stack: {context.tech_stack_text.strip() or 'general software project'}."
        )

        content_json = {
            "steps": [_step_to_dict(step) for step in steps],
            "tech_stack_summary": context.tech_stack_summary.model_dump(mode="json"),
        }

        row = self.explanations.upsert_section(
            project_id=project_id,
            section_type=ExplanationSectionType.LEARNING_ROADMAP,
            title=ROADMAP_TITLE,
            simple_explanation=introduction,
            viva_explanation=None,
            industry_explanation=None,
            content_json=content_json,
            display_order=ROADMAP_DISPLAY_ORDER,
        )
        row.review_status = ReviewStatus.PENDING
        row.ai_confidence = 0.9
        self.explanations.update(row)
        self.db.flush()

        logger.info(
            "learning_roadmap_generated",
            project_id=str(project_id),
            steps=len(steps),
        )
        return self._to_read_model(row, steps)

    def get_roadmap(self, project_id: uuid.UUID) -> LearningRoadmapRead:
        project = self.projects.get_by_id(project_id)
        if project is None:
            raise ProjectNotFoundError(str(project_id))

        row = self.explanations.get_by_section(
            project_id,
            ExplanationSectionType.LEARNING_ROADMAP,
        )
        if row is None:
            return self.generate_and_persist(project_id)

        steps = _steps_from_content_json(row.content_json)
        return self._to_read_model(row, steps)

    def _to_read_model(self, row, steps: list[RoadmapStepDraft | LearningRoadmapStep]) -> LearningRoadmapRead:
        parsed_steps = [
            step if isinstance(step, LearningRoadmapStep) else _draft_to_schema(step)
            for step in steps
        ]
        parsed_steps.sort(key=lambda item: item.order)
        return LearningRoadmapRead(
            id=row.id,
            project_id=row.project_id,
            title=row.title,
            introduction=row.simple_explanation,
            steps=parsed_steps,
            total_steps=len(parsed_steps),
        )


def _step_to_dict(step: RoadmapStepDraft) -> dict:
    return {
        "step_key": step.step_key,
        "order": step.order,
        "concept_title": step.concept_title,
        "simple_explanation": step.simple_explanation,
        "why_it_matters": step.why_it_matters,
        "project_usage": step.project_usage,
        "difficulty": step.difficulty,
        "resource_url": step.resource_url,
        "resource_label": step.resource_label,
    }


def _draft_to_schema(step: RoadmapStepDraft) -> LearningRoadmapStep:
    return LearningRoadmapStep(
        step_key=step.step_key,
        order=step.order,
        concept_title=step.concept_title,
        simple_explanation=step.simple_explanation,
        why_it_matters=step.why_it_matters,
        project_usage=step.project_usage,
        difficulty=step.difficulty,
        resource_url=step.resource_url,
        resource_label=step.resource_label,
    )


def _steps_from_content_json(content_json: dict | None) -> list[LearningRoadmapStep]:
    if not content_json:
        return []
    raw_steps = content_json.get("steps") or []
    steps: list[LearningRoadmapStep] = []
    for item in raw_steps:
        if not isinstance(item, dict):
            continue
        try:
            steps.append(LearningRoadmapStep.model_validate(item))
        except Exception:
            continue
    return steps
