"""Generate and serve industry upgrade recommendations."""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.core.exceptions import ProjectNotFoundError
from app.core.logging import get_logger
from app.models.enums import ExplanationSectionType, ReviewStatus
from app.repositories.project_child_repository import ProjectExplanationRepository
from app.repositories.project_repository import ProjectRepository
from app.schemas.industry_upgrade import IndustryImprovement, IndustryUpgradeRead
from app.services.explanation_context import ExplanationContextBuilder
from app.services.industry_upgrade_builder import (
    MATURITY_LABELS,
    IndustryImprovementDraft,
    IndustryUpgradeDraft,
    build_industry_upgrade,
)

logger = get_logger(__name__)

INDUSTRY_TITLE = "Industry Upgrade Advisor"
INDUSTRY_DISPLAY_ORDER = 12


class IndustryUpgradeService:
    """Analyzes projects and suggests encouraging industry-level improvements."""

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

    def generate_and_persist(self, project_id: uuid.UUID) -> IndustryUpgradeRead:
        project = self.projects.get_by_id(project_id)
        if project is None:
            raise ProjectNotFoundError(str(project_id))

        context = self.context_builder.build(project_id)
        draft = build_industry_upgrade(context)
        introduction = (
            f"This advisor shows how '{context.project_title}' compares to industry standards — "
            "with practical, encouraging steps you can add over time."
        )

        content_json = {
            "maturity_level": draft.maturity_level,
            "maturity_score": draft.maturity_score,
            "maturity_label": MATURITY_LABELS.get(draft.maturity_level, draft.maturity_level),
            "encouragement": draft.encouragement,
            "present_areas": list(draft.present_areas),
            "improvements": [_improvement_to_dict(item) for item in draft.improvements],
            "tech_stack_summary": context.tech_stack_summary.model_dump(mode="json"),
        }

        row = self.explanations.upsert_section(
            project_id=project_id,
            section_type=ExplanationSectionType.INDUSTRY,
            title=INDUSTRY_TITLE,
            simple_explanation=introduction,
            viva_explanation=None,
            industry_explanation=draft.encouragement,
            content_json=content_json,
            display_order=INDUSTRY_DISPLAY_ORDER,
        )
        row.review_status = ReviewStatus.PENDING
        row.ai_confidence = 0.9
        self.explanations.update(row)
        self.db.flush()

        logger.info(
            "industry_upgrade_generated",
            project_id=str(project_id),
            maturity_level=draft.maturity_level,
            maturity_score=draft.maturity_score,
            missing=sum(1 for item in draft.improvements if not item.already_present),
        )
        return self._to_read_model(row, draft)

    def get_upgrade(self, project_id: uuid.UUID) -> IndustryUpgradeRead:
        project = self.projects.get_by_id(project_id)
        if project is None:
            raise ProjectNotFoundError(str(project_id))

        row = self.explanations.get_by_section(project_id, ExplanationSectionType.INDUSTRY)
        if row is None or not _has_structured_upgrade(row.content_json):
            return self.generate_and_persist(project_id)

        draft = _draft_from_content_json(row.content_json)
        return self._to_read_model(row, draft)

    def _to_read_model(self, row, draft: IndustryUpgradeDraft) -> IndustryUpgradeRead:
        improvements = [_draft_to_schema(item) for item in draft.improvements]
        missing = [item for item in improvements if not item.already_present]
        return IndustryUpgradeRead(
            id=row.id,
            project_id=row.project_id,
            title=row.title,
            introduction=row.simple_explanation,
            maturity_level=draft.maturity_level,  # type: ignore[arg-type]
            maturity_label=MATURITY_LABELS.get(draft.maturity_level, draft.maturity_level),
            maturity_score=draft.maturity_score,
            encouragement=draft.encouragement,
            present_areas=list(draft.present_areas),  # type: ignore[arg-type]
            improvements=improvements,
            total_improvements=len(improvements),
            missing_count=len(missing),
        )


def _has_structured_upgrade(content_json: dict | None) -> bool:
    if not content_json:
        return False
    return isinstance(content_json.get("improvements"), list) and bool(content_json.get("maturity_level"))


def _improvement_to_dict(item: IndustryImprovementDraft) -> dict:
    return {
        "improvement_key": item.improvement_key,
        "area": item.area,
        "ui_group": item.ui_group,
        "title": item.title,
        "why_it_matters": item.why_it_matters,
        "how_to_add": item.how_to_add,
        "difficulty": item.difficulty,
        "priority": item.priority,
        "example_file_location": item.example_file_location,
        "already_present": item.already_present,
    }


def _draft_to_schema(item: IndustryImprovementDraft | IndustryImprovement) -> IndustryImprovement:
    if isinstance(item, IndustryImprovement):
        return item
    return IndustryImprovement(
        improvement_key=item.improvement_key,
        area=item.area,  # type: ignore[arg-type]
        ui_group=item.ui_group,  # type: ignore[arg-type]
        title=item.title,
        why_it_matters=item.why_it_matters,
        how_to_add=item.how_to_add,
        difficulty=item.difficulty,  # type: ignore[arg-type]
        priority=item.priority,  # type: ignore[arg-type]
        example_file_location=item.example_file_location,
        already_present=item.already_present,
    )


def _draft_from_content_json(content_json: dict) -> IndustryUpgradeDraft:
    raw_improvements = content_json.get("improvements") or []
    improvements: list[IndustryImprovementDraft] = []
    for item in raw_improvements:
        if not isinstance(item, dict):
            continue
        try:
            parsed = IndustryImprovement.model_validate(item)
            improvements.append(
                IndustryImprovementDraft(
                    improvement_key=parsed.improvement_key,
                    area=parsed.area,
                    ui_group=parsed.ui_group,
                    title=parsed.title,
                    why_it_matters=parsed.why_it_matters,
                    how_to_add=parsed.how_to_add,
                    difficulty=parsed.difficulty,
                    priority=parsed.priority,
                    example_file_location=parsed.example_file_location,
                    already_present=parsed.already_present,
                ),
            )
        except Exception:
            continue

    present_raw = content_json.get("present_areas") or []
    present = tuple(str(item) for item in present_raw if isinstance(item, str))
    return IndustryUpgradeDraft(
        maturity_level=str(content_json.get("maturity_level", "good_academic_project")),
        maturity_score=int(content_json.get("maturity_score", 0)),
        encouragement=str(content_json.get("encouragement", "")),
        present_areas=present,
        improvements=tuple(improvements),
    )
