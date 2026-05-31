"""Parse LLM Q&A responses into structured answer payloads."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass

from app.ai.explanation_parser import _extract_json
from app.analyzers.qa.keyword_search import SearchHit, extract_path_hints
from app.models.enums import AnswerLevel
from app.schemas.qa import AskQuestionResponse, RelatedFileRef

_JSON_BLOCK = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)


@dataclass
class QAContextSnapshot:
    project_title: str
    hits: list[SearchHit]
    has_explanations: bool
    has_files: bool
    has_modules: bool
    has_api_endpoints: bool
    has_db_entities: bool
    has_glossary: bool
    has_chunks: bool
    matched_file_paths: list[str]


def parse_qa_response(
    text: str,
    *,
    question: str,
    answer_level: AnswerLevel,
    question_id,
    context: QAContextSnapshot,
) -> AskQuestionResponse:
    if text.startswith("[MOCK:"):
        return build_mock_qa_response(
            question=question,
            answer_level=answer_level,
            question_id=question_id,
            context=context,
        )

    payload = _extract_json(text) or _extract_json_from_block(text)
    if payload is None:
        return AskQuestionResponse(
            question_id=question_id,
            answer=text.strip(),
            simple_summary=text.strip()[:280],
            related_files=_related_files_from_context(context),
            related_terms=_terms_from_hits(context.hits),
            suggested_followup_questions=_default_followups(context),
            viva_tip="Prepare to explain the main modules and one end-to-end user flow.",
            industry_note="Focus on validation, error handling, and test coverage in production.",
            answer_level=answer_level,
            context_notes=_context_notes(context),
        )

    related_files = _parse_related_files(payload.get("related_files"), context)
    related_terms = _parse_string_list(payload.get("related_terms"))
    followups = _parse_string_list(payload.get("suggested_followup_questions"))

    return AskQuestionResponse(
        question_id=question_id,
        answer=str(payload.get("answer") or "").strip() or text.strip(),
        simple_summary=str(payload.get("simple_summary") or "").strip()
        or str(payload.get("answer") or "")[:280],
        related_files=related_files,
        related_terms=related_terms or _terms_from_hits(context.hits),
        suggested_followup_questions=followups or _default_followups(context),
        viva_tip=_optional_str(payload.get("viva_tip")),
        industry_note=_optional_str(payload.get("industry_note")),
        answer_level=answer_level,
        context_notes=_context_notes(context),
    )


def build_mock_qa_response(
    *,
    question: str,
    answer_level: AnswerLevel,
    question_id,
    context: QAContextSnapshot,
) -> AskQuestionResponse:
    file_paths = context.matched_file_paths[:3]
    file_note = ", ".join(file_paths) if file_paths else "no specific files matched"
    answer = (
        f"Mock answer for '{context.project_title}' ({answer_level.value} level): "
        f"Based on available project data, here is a grounded response to "
        f"'{question}'. Relevant files: {file_note}."
    )
    return AskQuestionResponse(
        question_id=question_id,
        answer=answer,
        simple_summary=f"Mock summary about {context.project_title}.",
        related_files=_related_files_from_context(context),
        related_terms=_terms_from_hits(context.hits),
        suggested_followup_questions=_default_followups(context),
        viva_tip="Mock viva tip: explain one request flow from UI to database.",
        industry_note="Mock industry note: add logging, tests, and input validation.",
        answer_level=answer_level,
        context_notes=_context_notes(context),
    )


def _extract_json_from_block(text: str) -> dict | None:
    block = _JSON_BLOCK.search(text)
    if not block:
        return None
    try:
        return json.loads(block.group(1))
    except json.JSONDecodeError:
        return None


def _optional_str(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _parse_string_list(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(item).strip() for item in value if str(item).strip()]


def _parse_related_files(value: object, context: QAContextSnapshot) -> list[RelatedFileRef]:
    paths = _parse_string_list(value)
    if not paths:
        return _related_files_from_context(context)

    refs: list[RelatedFileRef] = []
    for path in paths[:8]:
        refs.append(RelatedFileRef(path=path, relevance="mentioned in answer"))
    return refs


def _related_files_from_context(context: QAContextSnapshot) -> list[RelatedFileRef]:
    refs: list[RelatedFileRef] = []
    for path in context.matched_file_paths[:8]:
        refs.append(RelatedFileRef(path=path, relevance="matched in retrieval"))
    for hit in context.hits:
        if hit.file_path and hit.file_path not in {ref.path for ref in refs}:
            refs.append(RelatedFileRef(path=hit.file_path, relevance=hit.source))
    return refs[:8]


def _terms_from_hits(hits: list[SearchHit]) -> list[str]:
    terms: list[str] = []
    for hit in hits:
        if hit.source == "glossary" and hit.title:
            terms.append(hit.title)
    return terms[:8]


def _default_followups(context: QAContextSnapshot) -> list[str]:
    followups = [
        "What is the main purpose of this project?",
        "Can you explain the architecture in simpler terms?",
    ]
    if context.has_api_endpoints:
        followups.append("How does the frontend call the backend APIs?")
    if context.has_db_entities:
        followups.append("Where is the database used in this project?")
    return followups[:4]


def _context_notes(context: QAContextSnapshot) -> str:
    found: list[str] = []
    missing: list[str] = []
    checks = [
        ("explanations", context.has_explanations),
        ("file metadata", context.has_files),
        ("modules", context.has_modules),
        ("API endpoints", context.has_api_endpoints),
        ("database entities", context.has_db_entities),
        ("glossary terms", context.has_glossary),
        ("code chunks", context.has_chunks),
    ]
    for label, available in checks:
        (found if available else missing).append(label)
    parts = []
    if found:
        parts.append(f"Found: {', '.join(found)}.")
    if missing:
        parts.append(f"Not found: {', '.join(missing)}.")
    return " ".join(parts)


def match_files_in_question(question: str, file_paths: list[str]) -> list[str]:
    hints = extract_path_hints(question)
    matched: list[str] = []
    lower_question = question.lower()
    for path in file_paths:
        basename = path.rsplit("/", 1)[-1].lower()
        if path in hints or basename in lower_question or path.lower() in lower_question:
            matched.append(path)
    return matched
