"""Parse quality review agent JSON responses."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from app.ai.explanation_parser import ParsedExplanation

_JSON_BLOCK = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)


@dataclass
class QualityReviewResult:
    quality_score: float
    quality_notes: list[str] = field(default_factory=list)
    dimensions: dict[str, float] = field(default_factory=dict)
    should_regenerate: bool = False
    improved_simple_explanation: str | None = None
    improved_viva_explanation: str | None = None
    improved_industry_explanation: str | None = None

    @property
    def quality_badge(self) -> str:
        if self.quality_score >= 0.75:
            return "good"
        if self.quality_score >= 0.6:
            return "needs_review"
        return "low_confidence"


def parse_quality_review_response(text: str) -> QualityReviewResult | None:
    payload = _extract_json(text)
    if payload is None:
        return None
    try:
        score = float(payload.get("quality_score", 0))
    except (TypeError, ValueError):
        score = 0.0
    notes = payload.get("quality_notes") or []
    if not isinstance(notes, list):
        notes = [str(notes)]
    dimensions = payload.get("dimensions") or {}
    if not isinstance(dimensions, dict):
        dimensions = {}
    cleaned_dims: dict[str, float] = {}
    for key, value in dimensions.items():
        try:
            cleaned_dims[str(key)] = round(float(value), 2)
        except (TypeError, ValueError):
            continue
    return QualityReviewResult(
        quality_score=round(max(min(score, 1.0), 0.0), 2),
        quality_notes=[str(note) for note in notes if str(note).strip()],
        dimensions=cleaned_dims,
        should_regenerate=bool(payload.get("should_regenerate")),
        improved_simple_explanation=_optional_str(payload.get("improved_simple_explanation")),
        improved_viva_explanation=_optional_str(payload.get("improved_viva_explanation")),
        improved_industry_explanation=_optional_str(payload.get("improved_industry_explanation")),
    )


def apply_targeted_improvements(
    parsed: ParsedExplanation,
    review: QualityReviewResult,
) -> ParsedExplanation:
    """Apply partial LLM fixes without a full rewrite when score is borderline."""
    if review.quality_score >= 0.65 or review.should_regenerate:
        return parsed
    return ParsedExplanation(
        simple_explanation=review.improved_simple_explanation or parsed.simple_explanation,
        viva_explanation=review.improved_viva_explanation or parsed.viva_explanation,
        industry_explanation=review.improved_industry_explanation or parsed.industry_explanation,
        content_json=dict(parsed.content_json or {}),
    )


def merge_review_into_content_json(
    content_json: dict | None,
    review: QualityReviewResult,
) -> dict:
    merged = dict(content_json or {})
    merged["quality_score"] = review.quality_score
    merged["quality_notes"] = review.quality_notes
    merged["quality_badge"] = review.quality_badge
    merged["quality_dimensions"] = review.dimensions
    return merged


def _extract_json(text: str) -> dict | None:
    block = _JSON_BLOCK.search(text)
    if block:
        try:
            return json.loads(block.group(1))
        except json.JSONDecodeError:
            pass
    stripped = text.strip()
    if stripped.startswith("{"):
        try:
            return json.loads(stripped)
        except json.JSONDecodeError:
            return None
    return None


def _optional_str(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None
