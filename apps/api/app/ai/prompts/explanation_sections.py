"""Prompt builders for explanation generator sections."""

from __future__ import annotations

from app.ai.prompts.architecture_prompt import build_architecture_prompt
from app.ai.prompts.basics_prompt import build_basics_prompt
from app.ai.prompts.overview_prompt import build_overview_prompt
from app.ai.prompts.viva_prompt import build_viva_prompt
from app.models.enums import ExplanationSectionType
from app.services.explanation_context import ExplanationContext

_JSON_INSTRUCTION = (
    "\n\nRespond with valid JSON only (no markdown fences):\n"
    "{\n"
    '  "simple_explanation": "student-friendly markdown",\n'
    '  "viva_explanation": "concise viva-ready text or null",\n'
    '  "industry_explanation": "industry-level notes or null",\n'
    '  "content_json": {\n'
    '    "bullet_points": [],\n'
    '    "file_references": [],\n'
    '    "not_detected": []\n'
    "  }\n"
    "}\n"
    "Rules: use simple language, do not invent features, say 'Not detected in this project.' "
    "when evidence is missing, cite file paths when known."
)

_STRICT_QUALITY_APPENDIX = (
    "\n\nSTRICT QUALITY REQUIREMENTS (previous attempt failed review):\n"
    "- Use very simple language suitable for first-year students.\n"
    "- Explain every technical term and acronym inline.\n"
    "- Cite at least two real file paths from the project context.\n"
    "- Do not invent features — say 'Not detected in this project.' when unsure.\n"
    "- Include beginner, viva, and industry fields where applicable.\n"
    "- Keep beginner explanation between 150 and 2500 characters.\n"
    "- Reference architecture/flow concepts when describing structure.\n"
    "- Define key terms inline for glossary support.\n"
)


def build_section_prompt(
    section_type: ExplanationSectionType,
    context: ExplanationContext,
    *,
    strict: bool = False,
) -> str:
    builders = {
        ExplanationSectionType.OVERVIEW: _overview,
        ExplanationSectionType.BASICS: _basics,
        ExplanationSectionType.ARCHITECTURE: _architecture,
        ExplanationSectionType.FRONTEND: _frontend,
        ExplanationSectionType.BACKEND: _backend,
        ExplanationSectionType.DATABASE: _database,
        ExplanationSectionType.AI: _ai,
        ExplanationSectionType.API_FLOW: _api_flow,
        ExplanationSectionType.CODE_FLOW: _code_flow,
        ExplanationSectionType.VIVA: _viva,
        ExplanationSectionType.INDUSTRY: _industry,
    }
    builder = builders.get(section_type)
    if builder is None:
        raise ValueError(f"No prompt builder for section: {section_type}")
    prompt = builder(context) + _JSON_INSTRUCTION
    if strict:
        prompt += _STRICT_QUALITY_APPENDIX
    return prompt


def _overview(context: ExplanationContext) -> str:
    return build_overview_prompt(
        project_name=context.project_title,
        tech_stack_summary=context.tech_stack_text,
        structure_summary=context.structure_text,
    )


def _basics(context: ExplanationContext) -> str:
    return build_basics_prompt(
        project_name=context.project_title,
        tech_stack_summary=context.tech_stack_text,
        languages=context.languages,
    ) + (
        "\n\nAlso cover frontend, backend, API, database, authentication, AI/ML, and "
        "deployment where detected. For each concept include simple meaning, example, and "
        "'Where this appears in your project'."
    )


def _architecture(context: ExplanationContext) -> str:
    return build_architecture_prompt(
        project_name=context.project_title,
        modules_summary=context.modules_text,
        api_summary=context.api_endpoints_text,
        db_summary=context.db_entities_text,
    ) + (
        "\n\nInclude beginner, viva, and industry perspectives in the respective JSON fields."
    )


def _frontend(context: ExplanationContext) -> str:
    if not context.has_frontend:
        return _not_detected_prompt("frontend", context)
    return (
        f"Explain the frontend of project '{context.project_title}'.\n\n"
        f"{context.to_context_block()}\n"
        "Cover framework, main folders, important pages/components, and how the frontend "
        "calls the backend. Include 'Where this appears in your project' with file paths."
    )


def _backend(context: ExplanationContext) -> str:
    if not context.has_backend:
        return _not_detected_prompt("backend", context)
    return (
        f"Explain the backend of project '{context.project_title}'.\n\n"
        f"{context.to_context_block()}\n"
        "Cover framework, routes/controllers/services/models, business logic flow, and "
        "auth/error handling if detected."
    )


def _database(context: ExplanationContext) -> str:
    if not context.has_database:
        return _not_detected_prompt("database", context)
    return (
        f"Explain the database layer of project '{context.project_title}'.\n\n"
        f"{context.to_context_block()}\n"
        "Cover tables/models/collections, relationships, CRUD operations, and where the DB "
        "is connected in code."
    )


def _ai(context: ExplanationContext) -> str:
    if not context.has_ai:
        return _not_detected_prompt("AI/ML", context)
    return (
        f"Explain the AI/ML parts of project '{context.project_title}'.\n\n"
        f"{context.to_context_block()}\n"
        "Cover libraries, model/inference/training files, and input/output flow."
    )


def _api_flow(context: ExplanationContext) -> str:
    return (
        f"Explain API flow for project '{context.project_title}'.\n\n"
        f"{context.to_context_block()}\n"
        "Cover important APIs, request/response idea, and which frontend files call which "
        "backend routes where evidence exists."
    )


def _code_flow(context: ExplanationContext) -> str:
    return (
        f"Explain important user action flows for project '{context.project_title}'.\n\n"
        f"{context.to_context_block()}\n"
        "Pick real flows supported by evidence (login, signup, upload, form submit, "
        "dashboard load). Explain step-by-step. If a flow is not detected, say so."
    )


def _viva(context: ExplanationContext) -> str:
    return build_viva_prompt(
        project_name=context.project_title,
        overview_summary=context.structure_text,
        tech_stack_summary=context.tech_stack_text,
        architecture_summary=context.modules_text,
    ) + (
        "\n\nProvide 20 viva questions with simple answers, follow-up questions, and "
        "common mistakes in content_json."
    )


def _industry(context: ExplanationContext) -> str:
    return (
        f"Provide industry-level improvement guidance for project '{context.project_title}'.\n\n"
        f"{context.to_context_block()}\n"
        "Cover current project level, how to make it industry-ready, security, logging, "
        "validation, testing, deployment, and scalability."
    )


def _not_detected_prompt(layer: str, context: ExplanationContext) -> str:
    return (
        f"The {layer} layer was not clearly detected for '{context.project_title}'.\n"
        f"Context:\n{context.tech_stack_text}\n"
        f"Return JSON stating 'Not detected in this project.' in simple_explanation."
    )
