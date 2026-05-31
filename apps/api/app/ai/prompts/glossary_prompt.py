"""Technical glossary generation prompt."""

from __future__ import annotations

from app.ai.prompts.base import PromptTemplate

GLOSSARY_PROMPT = PromptTemplate(
    name="glossary",
    description="Definitions of technical terms found in the project.",
    system=(
        "You are Projiverse, creating a student-friendly glossary. "
        "Define terms simply first, then add a slightly deeper note. "
        "Only define terms that appear in or relate to the provided context."
    ),
    user=(
        "Create a glossary for this project.\n\n"
        "Project name: {project_name}\n"
        "Tech stack summary: {tech_stack_summary}\n"
        "Important files and symbols: {symbols_summary}\n\n"
        "For each term provide:\n"
        "- Term\n"
        "- Simple definition (1-2 sentences)\n"
        "- Where it appears in this project\n"
    ),
)


def build_glossary_prompt(
    *,
    project_name: str,
    tech_stack_summary: str,
    symbols_summary: str,
) -> str:
    return GLOSSARY_PROMPT.build_single_prompt(
        project_name=project_name,
        tech_stack_summary=tech_stack_summary,
        symbols_summary=symbols_summary,
    )
