"""Parse LLM explanation responses into structured section payloads."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from app.services.explanation_context import ExplanationContext

_JSON_BLOCK = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)


@dataclass
class ParsedExplanation:
    simple_explanation: str
    viva_explanation: str | None = None
    industry_explanation: str | None = None
    content_json: dict = field(default_factory=dict)


def parse_explanation_response(
    text: str,
    *,
    section_type: str,
    context: ExplanationContext,
) -> ParsedExplanation:
    if text.startswith("[MOCK:"):
        return build_mock_explanation(section_type, context)

    payload = _extract_json(text)
    if payload is not None:
        return ParsedExplanation(
            simple_explanation=str(payload.get("simple_explanation") or text.strip()),
            viva_explanation=_optional_str(payload.get("viva_explanation")),
            industry_explanation=_optional_str(payload.get("industry_explanation")),
            content_json=payload.get("content_json") or {},
        )

    return ParsedExplanation(
        simple_explanation=text.strip(),
        content_json={"raw_response": True, "section_type": section_type},
    )


def build_mock_explanation(section_type: str, context: ExplanationContext) -> ParsedExplanation:
    title = context.project_title
    simple = (
        f"This is a mock {section_type} explanation for '{title}'. "
        "It is generated deterministically for testing without calling OpenRouter."
    )
    viva = (
        f"Viva mock: {title} uses {context.languages}. "
        "Explain the main modules and one user flow."
    )
    industry = (
        f"Industry mock: add tests, validation, structured logging, and deployment "
        f"automation for '{title}'."
    )
    content = {
        "section_type": section_type,
        "mock": True,
        "project_title": title,
        "has_frontend": context.has_frontend,
        "has_backend": context.has_backend,
        "has_database": context.has_database,
        "has_ai": context.has_ai,
        "file_references": _first_file_paths(context),
        "highlights": [
            f"Tech stack: {context.tech_stack_summary.natural_language_summary or 'unknown'}",
        ],
    }
    industry_sections = {"architecture", "industry", "viva"}
    return ParsedExplanation(
        simple_explanation=simple,
        viva_explanation=viva,
        industry_explanation=industry if section_type in industry_sections else None,
        content_json=content,
    )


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


def _first_file_paths(context: ExplanationContext) -> list[str]:
    lines = [
        line.strip()[2:]
        for line in context.file_summary_text.splitlines()
        if line.strip().startswith("- ")
    ]
    paths: list[str] = []
    for line in lines[:5]:
        path = line.split(" (role:", 1)[0].strip()
        if path:
            paths.append(path)
    return paths
