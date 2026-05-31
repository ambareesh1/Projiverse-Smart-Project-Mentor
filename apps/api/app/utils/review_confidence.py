"""Heuristics for admin review confidence warnings."""

from __future__ import annotations

from app.models.project_content import ProjectExplanation

LOW_CONFIDENCE_THRESHOLD = 0.6
GOOD_QUALITY_THRESHOLD = 0.75


def quality_badge_from_score(score: float | None) -> str:
    if score is None:
        return "low_confidence"
    if score >= GOOD_QUALITY_THRESHOLD:
        return "good"
    if score >= LOW_CONFIDENCE_THRESHOLD:
        return "needs_review"
    return "low_confidence"


def extract_quality_score(explanation: ProjectExplanation) -> float | None:
    if explanation.content_json:
        if "quality_score" in explanation.content_json:
            try:
                return float(explanation.content_json["quality_score"])
            except (TypeError, ValueError):
                pass
        if "confidence_score" in explanation.content_json:
            try:
                return float(explanation.content_json["confidence_score"])
            except (TypeError, ValueError):
                pass
    if explanation.ai_confidence is not None:
        return explanation.ai_confidence
    return None


def extract_quality_badge(explanation: ProjectExplanation) -> str:
    if explanation.content_json and explanation.content_json.get("quality_badge"):
        badge = str(explanation.content_json["quality_badge"])
        if badge in {"good", "needs_review", "low_confidence"}:
            return badge
    score = extract_quality_score(explanation)
    return quality_badge_from_score(score)


def extract_quality_notes(explanation: ProjectExplanation) -> list[str]:
    if not explanation.content_json:
        return []
    notes = explanation.content_json.get("quality_notes")
    if isinstance(notes, list):
        return [str(note) for note in notes if str(note).strip()]
    return []


def estimate_ai_confidence(explanation: ProjectExplanation) -> float:
    stored = extract_quality_score(explanation)
    if stored is not None:
        return round(max(min(stored, 1.0), 0.0), 2)

    score = 0.82
    text_len = len(explanation.simple_explanation or "")
    if text_len < 120:
        score -= 0.25
    elif text_len < 250:
        score -= 0.1
    if not explanation.viva_explanation:
        score -= 0.08
    if not explanation.industry_explanation:
        score -= 0.05
    return round(max(min(score, 1.0), 0.35), 2)


def is_low_confidence(confidence: float | None) -> bool:
    if confidence is None:
        return True
    return confidence < LOW_CONFIDENCE_THRESHOLD
