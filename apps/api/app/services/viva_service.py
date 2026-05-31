"""Generate and serve project-specific viva preparation content."""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.core.exceptions import ProjectNotFoundError
from app.core.logging import get_logger
from app.models.enums import ExplanationSectionType, ReviewStatus
from app.repositories.project_child_repository import ProjectExplanationRepository
from app.repositories.project_repository import ProjectRepository
from app.schemas.viva import VivaPrepRead, VivaQuestion
from app.services.explanation_context import ExplanationContextBuilder
from app.services.viva_builder import (
    VivaQuestionDraft,
    build_viva_questions,
    viva_categories_from_questions,
)

logger = get_logger(__name__)

VIVA_TITLE = "Viva Preparation"
VIVA_DISPLAY_ORDER = 11


class VivaPrepService:
    """Builds speakable viva Q&A from detected project analysis."""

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

    def generate_and_persist(self, project_id: uuid.UUID) -> VivaPrepRead:
        project = self.projects.get_by_id(project_id)
        if project is None:
            raise ProjectNotFoundError(str(project_id))

        context = self.context_builder.build(project_id)
        drafts = build_viva_questions(context)
        categories = viva_categories_from_questions(drafts)
        introduction = (
            f"Practice these viva questions for '{context.project_title}'. "
            "Answers are short so you can speak them aloud — expand only if the examiner asks. "
            f"Stack detected: {context.tech_stack_text.strip() or 'general software project'}."
        )

        content_json = {
            "categories": categories,
            "questions": [_question_to_dict(item) for item in drafts],
            "tech_stack_summary": context.tech_stack_summary.model_dump(mode="json"),
        }

        row = self.explanations.upsert_section(
            project_id=project_id,
            section_type=ExplanationSectionType.VIVA,
            title=VIVA_TITLE,
            simple_explanation=introduction,
            viva_explanation=None,
            industry_explanation=None,
            content_json=content_json,
            display_order=VIVA_DISPLAY_ORDER,
        )
        row.review_status = ReviewStatus.PENDING
        row.ai_confidence = 0.88
        self.explanations.update(row)
        self.db.flush()

        logger.info(
            "viva_prep_generated",
            project_id=str(project_id),
            questions=len(drafts),
            categories=len(categories),
        )
        return self._to_read_model(row, drafts, categories)

    def get_viva(self, project_id: uuid.UUID) -> VivaPrepRead:
        project = self.projects.get_by_id(project_id)
        if project is None:
            raise ProjectNotFoundError(str(project_id))

        row = self.explanations.get_by_section(project_id, ExplanationSectionType.VIVA)
        if row is None or not _has_structured_questions(row.content_json):
            return self.generate_and_persist(project_id)

        questions = _questions_from_content_json(row.content_json)
        categories_raw = (row.content_json or {}).get("categories", [])
        categories = [c for c in categories_raw if isinstance(c, str)] if categories_raw else []
        return self._to_read_model(row, questions, categories)

    def _to_read_model(
        self,
        row,
        questions: list[VivaQuestionDraft | VivaQuestion],
        categories: list[str],
    ) -> VivaPrepRead:
        parsed = [
            item if isinstance(item, VivaQuestion) else _draft_to_schema(item)
            for item in questions
        ]
        parsed.sort(key=lambda q: (q.category, q.order))
        cat_list = [c for c in categories if isinstance(c, str)]
        if not cat_list:
            cat_list = viva_categories_from_questions(
                [
                    VivaQuestionDraft(
                        question_key=q.question_key,
                        category=q.category,
                        order=q.order,
                        question=q.question,
                        suggested_answer=q.suggested_answer,
                        common_mistakes=q.common_mistakes,
                        confidence_tip=q.confidence_tip,
                        difficulty=q.difficulty,
                        follow_up_questions=tuple(q.follow_up_questions),
                    )
                    for q in parsed
                ],
            )
        return VivaPrepRead(
            id=row.id,
            project_id=row.project_id,
            title=row.title,
            introduction=row.simple_explanation,
            categories=cat_list,  # type: ignore[arg-type]
            questions=parsed,
            total_questions=len(parsed),
        )


def _has_structured_questions(content_json: dict | None) -> bool:
    if not content_json:
        return False
    raw = content_json.get("questions")
    return isinstance(raw, list) and len(raw) > 0


def _question_to_dict(item: VivaQuestionDraft) -> dict:
    return {
        "question_key": item.question_key,
        "category": item.category,
        "order": item.order,
        "question": item.question,
        "suggested_answer": item.suggested_answer,
        "common_mistakes": item.common_mistakes,
        "confidence_tip": item.confidence_tip,
        "difficulty": item.difficulty,
        "follow_up_questions": list(item.follow_up_questions),
    }


def _draft_to_schema(item: VivaQuestionDraft) -> VivaQuestion:
    return VivaQuestion(
        question_key=item.question_key,
        category=item.category,  # type: ignore[arg-type]
        order=item.order,
        question=item.question,
        suggested_answer=item.suggested_answer,
        common_mistakes=item.common_mistakes,
        confidence_tip=item.confidence_tip,
        difficulty=item.difficulty,  # type: ignore[arg-type]
        follow_up_questions=list(item.follow_up_questions),
    )


def _questions_from_content_json(content_json: dict | None) -> list[VivaQuestion]:
    if not content_json:
        return []
    raw = content_json.get("questions") or []
    questions: list[VivaQuestion] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        try:
            questions.append(VivaQuestion.model_validate(item))
        except Exception:
            continue
    return questions
