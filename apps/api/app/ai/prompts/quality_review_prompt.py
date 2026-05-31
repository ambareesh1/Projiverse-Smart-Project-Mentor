"""Prompt for the explanation quality review agent."""

from __future__ import annotations

import json

from app.ai.explanation_parser import ParsedExplanation
from app.models.enums import ExplanationSectionType
from app.services.explanation_context import ExplanationContext
from app.utils.explanation_quality_heuristics import HeuristicReviewResult


def build_quality_review_prompt(
    *,
    section_type: ExplanationSectionType,
    section_title: str,
    parsed: ParsedExplanation,
    context: ExplanationContext,
    heuristics: HeuristicReviewResult,
) -> str:
    heuristic_json = json.dumps(
        {
            "quality_score": heuristics.quality_score,
            "dimensions": heuristics.dimensions.as_dict(),
            "notes": heuristics.quality_notes,
        },
        indent=2,
    )
    return (
        "You are a Quality Review Agent for a student learning platform.\n"
        "Review the generated explanation section against the project evidence.\n"
        "Do NOT rewrite everything unless quality is poor. Prefer structured feedback.\n"
        "Never invent project features not supported by the context.\n\n"
        f"Section: {section_title} ({section_type.value})\n\n"
        "Project context (ground truth):\n"
        f"{context.to_context_block()[:6000]}\n\n"
        "Generated content:\n"
        f"simple_explanation:\n{parsed.simple_explanation[:2500]}\n\n"
        f"viva_explanation:\n{(parsed.viva_explanation or 'null')[:1200]}\n\n"
        f"industry_explanation:\n{(parsed.industry_explanation or 'null')[:1200]}\n\n"
        f"content_json:\n{json.dumps(parsed.content_json or {}, indent=2)[:1500]}\n\n"
        "Heuristic pre-checks:\n"
        f"{heuristic_json}\n\n"
        "Evaluate these criteria (0.0 to 1.0 each):\n"
        "1. Simple enough language for beginners\n"
        "2. Technical terms explained\n"
        "3. Mentions actual project files from context\n"
        "4. Avoids hallucination / unsupported claims\n"
        "5. Includes a useful beginner explanation\n"
        "6. Includes viva explanation where useful\n"
        "7. Includes industry note where useful\n"
        "8. Length is appropriate (not too long/short)\n"
        "9. Diagrams/flows referenced correctly where relevant\n"
        "10. Glossary terms available or defined inline\n\n"
        "Respond with valid JSON only:\n"
        "{\n"
        '  "quality_score": 0.0,\n'
        '  "quality_notes": ["short actionable note"],\n'
        '  "dimensions": {\n'
        '    "simple_language": 0.0,\n'
        '    "terms_explained": 0.0,\n'
        '    "project_files": 0.0,\n'
        '    "avoids_hallucination": 0.0,\n'
        '    "beginner_explanation": 0.0,\n'
        '    "viva_explanation": 0.0,\n'
        '    "industry_explanation": 0.0,\n'
        '    "length_appropriate": 0.0,\n'
        '    "diagram_references": 0.0,\n'
        '    "glossary_coverage": 0.0\n'
        "  },\n"
        '  "should_regenerate": false,\n'
        '  "improved_simple_explanation": null,\n'
        '  "improved_viva_explanation": null,\n'
        '  "improved_industry_explanation": null\n'
        "}\n"
        "Set should_regenerate true only if quality_score < 0.65 or hallucination risk is high.\n"
        "Only provide improved_* fields for targeted fixes — not full rewrites unless necessary."
    )
