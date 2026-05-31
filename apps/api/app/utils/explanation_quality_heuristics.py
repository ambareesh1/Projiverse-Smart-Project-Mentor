"""Heuristic quality checks for generated explanation sections."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.ai.explanation_parser import ParsedExplanation
from app.models.enums import ExplanationSectionType
from app.services.explanation_context import ExplanationContext

_COMPLEX_WORDS = frozenset(
    {
        "leverage",
        "utilize",
        "paradigm",
        "synergize",
        "holistic",
        "robustly",
        "elucidate",
        "aforementioned",
    }
)
_ACRONYM = re.compile(r"\b[A-Z]{2,6}\b")
_FILE_PATH = re.compile(
    r"(?:[\w.-]+/)+[\w.-]+\.(?:py|ts|tsx|js|jsx|java|go|rs|php|sql|yaml|yml|json|md)\b",
    re.IGNORECASE,
)
_HALLUCINATION_MARKERS = (
    "not detected in this project",
    "not found in this project",
    "could not be detected",
    "no evidence",
)


@dataclass
class QualityDimensionScores:
    simple_language: float = 0.0
    terms_explained: float = 0.0
    project_files: float = 0.0
    avoids_hallucination: float = 0.0
    beginner_explanation: float = 0.0
    viva_explanation: float = 0.0
    industry_explanation: float = 0.0
    length_appropriate: float = 0.0
    diagram_references: float = 0.0
    glossary_coverage: float = 0.0

    def as_dict(self) -> dict[str, float]:
        return {
            "simple_language": round(self.simple_language, 2),
            "terms_explained": round(self.terms_explained, 2),
            "project_files": round(self.project_files, 2),
            "avoids_hallucination": round(self.avoids_hallucination, 2),
            "beginner_explanation": round(self.beginner_explanation, 2),
            "viva_explanation": round(self.viva_explanation, 2),
            "industry_explanation": round(self.industry_explanation, 2),
            "length_appropriate": round(self.length_appropriate, 2),
            "diagram_references": round(self.diagram_references, 2),
            "glossary_coverage": round(self.glossary_coverage, 2),
        }

    def overall_score(self) -> float:
        values = list(self.as_dict().values())
        return round(sum(values) / len(values), 2) if values else 0.0


@dataclass
class HeuristicReviewResult:
    dimensions: QualityDimensionScores
    quality_notes: list[str] = field(default_factory=list)
    should_regenerate: bool = False

    @property
    def quality_score(self) -> float:
        return self.dimensions.overall_score()


def run_heuristic_review(
    parsed: ParsedExplanation,
    *,
    section_type: ExplanationSectionType,
    context: ExplanationContext,
    glossary_terms: list[str] | None = None,
) -> HeuristicReviewResult:
    notes: list[str] = []
    dimensions = QualityDimensionScores()
    simple = parsed.simple_explanation or ""
    combined = " ".join(
        filter(
            None,
            [simple, parsed.viva_explanation or "", parsed.industry_explanation or ""],
        ),
    )
    content = parsed.content_json or {}

    dimensions.simple_language = _score_simple_language(simple, notes)
    dimensions.terms_explained = _score_terms_explained(combined, notes)
    dimensions.project_files = _score_project_files(parsed, context, notes)
    dimensions.avoids_hallucination = _score_hallucination(parsed, context, notes)
    dimensions.beginner_explanation = _score_beginner(simple, notes)
    dimensions.viva_explanation = _score_viva(parsed, section_type, notes)
    dimensions.industry_explanation = _score_industry(parsed, section_type, notes)
    dimensions.length_appropriate = _score_length(simple, notes)
    dimensions.diagram_references = _score_diagrams(combined, section_type, notes)
    dimensions.glossary_coverage = _score_glossary(combined, glossary_terms or [], notes)

    result = HeuristicReviewResult(dimensions=dimensions, quality_notes=notes)
    score = result.quality_score
    if score < 0.65 or content.get("raw_response"):
        result.should_regenerate = True
        if content.get("raw_response"):
            notes.append("Response was not valid JSON — regenerate with stricter formatting.")
    return result


def _score_simple_language(text: str, notes: list[str]) -> float:
    if not text.strip():
        notes.append("Beginner explanation is missing.")
        return 0.0
    sentences = [part.strip() for part in re.split(r"[.!?]+", text) if part.strip()]
    if not sentences:
        return 0.5
    avg_words = sum(len(sentence.split()) for sentence in sentences) / len(sentences)
    complex_hits = sum(1 for word in _COMPLEX_WORDS if word in text.lower())
    score = 1.0
    if avg_words > 28:
        score -= 0.25
        notes.append("Sentences are too long for beginner readers.")
    if complex_hits:
        score -= min(0.2, complex_hits * 0.08)
        notes.append("Some wording may be too advanced — prefer plain language.")
    return max(score, 0.2)


def _score_terms_explained(text: str, notes: list[str]) -> float:
    acronyms = _ACRONYM.findall(text)
    if not acronyms:
        return 1.0
    explained = 0
    for acronym in set(acronyms):
        pattern = re.compile(rf"{re.escape(acronym)}\s*[\(\[]|{re.escape(acronym)}\s*[-–—]\s*", re.I)
        if pattern.search(text):
            explained += 1
    ratio = explained / len(set(acronyms))
    if ratio < 0.5:
        notes.append("Some technical acronyms are not explained inline.")
    return max(ratio, 0.35)


def _score_project_files(
    parsed: ParsedExplanation,
    context: ExplanationContext,
    notes: list[str],
) -> float:
    known_paths = _known_file_paths(context)
    refs = set(parsed.content_json.get("file_references") or [])
    refs.update(_FILE_PATH.findall(parsed.simple_explanation or ""))
    if not known_paths:
        return 0.7 if refs else 0.5
    if not refs:
        notes.append("No project file paths were referenced.")
        return 0.35
    matched = sum(1 for ref in refs if any(ref in known or known.endswith(ref) for known in known_paths))
    ratio = matched / max(len(refs), 1)
    if ratio < 0.5:
        notes.append("Referenced files may not match the analyzed project tree.")
    return max(ratio, 0.3)


def _score_hallucination(
    parsed: ParsedExplanation,
    context: ExplanationContext,
    notes: list[str],
) -> float:
    text = (parsed.simple_explanation or "").lower()
    score = 1.0
    claims = [
        ("react", context.has_frontend),
        ("frontend", context.has_frontend),
        ("fastapi", context.has_backend),
        ("backend", context.has_backend),
        ("database", context.has_database),
        ("postgresql", context.has_database),
        ("machine learning", context.has_ai),
        (" ai ", context.has_ai),
    ]
    for keyword, detected in claims:
        if keyword in text and not detected:
            score -= 0.15
            notes.append(f"Mentions '{keyword.strip()}' but analysis did not detect it.")
    if any(marker in text for marker in _HALLUCINATION_MARKERS):
        score = min(score + 0.1, 1.0)
    not_detected = parsed.content_json.get("not_detected") or []
    if isinstance(not_detected, list) and not_detected:
        score = min(score + 0.05, 1.0)
    return max(score, 0.25)


def _score_beginner(text: str, notes: list[str]) -> float:
    length = len(text.strip())
    if length < 80:
        notes.append("Beginner explanation is too short.")
        return 0.3
    if length < 150:
        notes.append("Beginner explanation could be more detailed.")
        return 0.65
    return 1.0


def _score_viva(
    parsed: ParsedExplanation,
    section_type: ExplanationSectionType,
    notes: list[str],
) -> float:
    needs_viva = section_type in {
        ExplanationSectionType.VIVA,
        ExplanationSectionType.ARCHITECTURE,
        ExplanationSectionType.OVERVIEW,
    }
    if not needs_viva:
        return 1.0 if parsed.viva_explanation else 0.85
    if not parsed.viva_explanation or len(parsed.viva_explanation.strip()) < 60:
        notes.append("Viva explanation is missing or too brief for this section.")
        return 0.35
    return 1.0


def _score_industry(
    parsed: ParsedExplanation,
    section_type: ExplanationSectionType,
    notes: list[str],
) -> float:
    needs_industry = section_type in {
        ExplanationSectionType.INDUSTRY,
        ExplanationSectionType.ARCHITECTURE,
    }
    if not needs_industry:
        return 1.0 if parsed.industry_explanation else 0.85
    if not parsed.industry_explanation or len(parsed.industry_explanation.strip()) < 60:
        notes.append("Industry note is missing or too brief for this section.")
        return 0.35
    return 1.0


def _score_length(text: str, notes: list[str]) -> float:
    length = len(text.strip())
    if length > 4500:
        notes.append("Explanation may be too long for students.")
        return 0.45
    if length > 3500:
        return 0.75
    if length < 80:
        return 0.3
    return 1.0


def _score_diagrams(text: str, section_type: ExplanationSectionType, notes: list[str]) -> float:
    diagram_sections = {
        ExplanationSectionType.ARCHITECTURE,
        ExplanationSectionType.API_FLOW,
        ExplanationSectionType.CODE_FLOW,
    }
    if section_type not in diagram_sections:
        return 1.0
    markers = ("diagram", "flow", "architecture", "sequence", "component", "module")
    if any(marker in text.lower() for marker in markers):
        return 1.0
    notes.append("Section should reference architecture or flow diagrams.")
    return 0.5


def _score_glossary(text: str, glossary_terms: list[str], notes: list[str]) -> float:
    if glossary_terms:
        hits = sum(1 for term in glossary_terms if term.lower() in text.lower())
        ratio = hits / max(len(glossary_terms), 1)
        if ratio < 0.1:
            notes.append("Few glossary terms appear in this section.")
        return max(min(ratio * 2, 1.0), 0.4)
    definition_markers = (" means ", " refers to ", " is a ", " stands for ", "definition")
    if any(marker in text.lower() for marker in definition_markers):
        return 1.0
    notes.append("Define technical terms inline until glossary is available.")
    return 0.7


def _known_file_paths(context: ExplanationContext) -> set[str]:
    paths: set[str] = set()
    for line in context.file_summary_text.splitlines():
        line = line.strip()
        if line.startswith("- "):
            path = line[2:].split(" (role:", 1)[0].strip()
            if path:
                paths.add(path.replace("\\", "/"))
    return paths
