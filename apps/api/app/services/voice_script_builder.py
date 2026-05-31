"""Build short mentor-style voice scripts from explanation text."""

from __future__ import annotations

import re

from app.models.project_content import ProjectExplanation

DEFAULT_MAX_WORDS = 350
WORDS_PER_MINUTE = 150


def estimate_duration_seconds(word_count: int) -> float:
    return round(max(word_count / WORDS_PER_MINUTE, 0.25) * 60, 1)


def build_voice_script(
    explanation: ProjectExplanation,
    *,
    voice_style: str = "mentor",
    max_words: int = DEFAULT_MAX_WORDS,
) -> str:
    """
    Create a concise spoken script (roughly 1–3 minutes).
    Uses simple_explanation as the primary source — no LLM call.
    """
    source = explanation.simple_explanation.strip()
    if explanation.viva_explanation and voice_style == "viva":
        source = explanation.viva_explanation.strip()
    elif explanation.industry_explanation and voice_style == "industry":
        source = explanation.industry_explanation.strip()

    intro = _build_intro(explanation.title, voice_style)
    outro = _build_outro(voice_style)
    reserved = len(intro.split()) + len(outro.split()) + 20
    body_budget = max(max_words - reserved, 120)
    body = _truncate_to_words(source, body_budget)

    return f"{intro}\n\n{body}\n\n{outro}".strip()


def _build_intro(title: str, voice_style: str) -> str:
    if voice_style == "viva":
        return (
            f"Quick viva prep for {title}. "
            "I'll highlight what examiners usually care about."
        )
    if voice_style == "industry":
        return (
            f"Let's look at {title} from an industry perspective — "
            "practical and professional."
        )
    return (
        f"Hey there! I'm your project mentor. "
        f"Let's walk through {title} together, step by step."
    )


def _build_outro(voice_style: str) -> str:
    if voice_style == "viva":
        return "Review the written section once more before your viva. You've got this!"
    return (
        "That's the core idea for this section. "
        "Take your time with the written explanation too — learning is not a race."
    )


def _truncate_to_words(text: str, max_words: int) -> str:
    cleaned = re.sub(r"\s+", " ", text).strip()
    words = cleaned.split()
    if len(words) <= max_words:
        return cleaned

    truncated = " ".join(words[:max_words])
    last_period = truncated.rfind(".")
    if last_period > len(truncated) * 0.55:
        return truncated[: last_period + 1]
    return f"{truncated}…"
