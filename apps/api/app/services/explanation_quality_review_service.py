"""Quality Review Agent — scores and improves generated explanation sections."""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.ai.explanation_parser import ParsedExplanation
from app.ai.llm_gateway import LLMGateway, ModelType, get_llm_gateway
from app.ai.prompts.quality_review_prompt import build_quality_review_prompt
from app.ai.quality_review_parser import (
    QualityReviewResult,
    apply_targeted_improvements,
    merge_review_into_content_json,
    parse_quality_review_response,
)
from app.core.logging import get_logger
from app.models.enums import ExplanationSectionType
from app.repositories.project_child_repository import ProjectGlossaryTermRepository
from app.services.explanation_context import ExplanationContext
from app.services.explanation_section_specs import SectionSpec
from app.utils.explanation_quality_heuristics import HeuristicReviewResult, run_heuristic_review
from app.utils.review_confidence import quality_badge_from_score

logger = get_logger(__name__)

_REGENERATE_THRESHOLD = 0.65


class ExplanationQualityReviewService:
    """Reviews explanation sections for student-readiness and grounded accuracy."""

    def __init__(self, db: Session, *, gateway: LLMGateway | None = None) -> None:
        self.db = db
        self.gateway = gateway or get_llm_gateway()
        self.glossary = ProjectGlossaryTermRepository(db)

    def review_section(
        self,
        parsed: ParsedExplanation,
        *,
        spec: SectionSpec,
        context: ExplanationContext,
        project_id: uuid.UUID | None = None,
    ) -> QualityReviewResult:
        glossary_terms = self._load_glossary_terms(project_id or context.project_id)
        heuristics = run_heuristic_review(
            parsed,
            section_type=spec.section_type,
            context=context,
            glossary_terms=glossary_terms,
        )

        if self.gateway.mock_mode:
            review = self._review_from_heuristics(heuristics)
        else:
            review = self._review_with_llm(
                parsed,
                spec=spec,
                context=context,
                heuristics=heuristics,
            )

        if review.quality_score < _REGENERATE_THRESHOLD and not review.should_regenerate:
            review.should_regenerate = True

        logger.info(
            "explanation_quality_reviewed",
            section_type=spec.section_type.value,
            quality_score=review.quality_score,
            quality_badge=review.quality_badge,
            should_regenerate=review.should_regenerate,
        )
        return review

    def enrich_parsed_explanation(
        self,
        parsed: ParsedExplanation,
        review: QualityReviewResult,
    ) -> ParsedExplanation:
        updated = apply_targeted_improvements(parsed, review)
        updated.content_json = merge_review_into_content_json(updated.content_json, review)
        return updated

    def _review_from_heuristics(self, heuristics: HeuristicReviewResult) -> QualityReviewResult:
        score = heuristics.quality_score
        return QualityReviewResult(
            quality_score=score,
            quality_notes=heuristics.quality_notes,
            dimensions=heuristics.dimensions.as_dict(),
            should_regenerate=heuristics.should_regenerate,
        )

    def _review_with_llm(
        self,
        parsed: ParsedExplanation,
        *,
        spec: SectionSpec,
        context: ExplanationContext,
        heuristics: HeuristicReviewResult,
    ) -> QualityReviewResult:
        prompt = build_quality_review_prompt(
            section_type=spec.section_type,
            section_title=spec.title,
            parsed=parsed,
            context=context,
            heuristics=heuristics,
        )
        result = self.gateway.generate_text(
            prompt,
            model_type=ModelType.CHEAP,
            temperature=0.1,
            max_tokens=1200,
        )
        llm_review = parse_quality_review_response(result.text)
        if llm_review is None:
            return self._review_from_heuristics(heuristics)

        if not llm_review.dimensions:
            llm_review.dimensions = heuristics.dimensions.as_dict()
        if not llm_review.quality_notes:
            llm_review.quality_notes = list(heuristics.quality_notes)
        llm_review.quality_score = round(
            (llm_review.quality_score + heuristics.quality_score) / 2,
            2,
        )
        llm_review.should_regenerate = (
            llm_review.should_regenerate or heuristics.should_regenerate
        )
        return llm_review

    def _load_glossary_terms(self, project_id: uuid.UUID) -> list[str]:
        try:
            rows = self.glossary.list_all_by_project(project_id)
            return [row.term for row in rows if not row.is_hidden]
        except Exception:
            return []
