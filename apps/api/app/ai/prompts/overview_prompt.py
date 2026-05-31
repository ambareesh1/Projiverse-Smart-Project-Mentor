"""Project overview explanation prompt."""

from __future__ import annotations

from app.ai.prompts.base import PromptTemplate

OVERVIEW_PROMPT = PromptTemplate(
    name="overview",
    description="High-level project summary for beginners.",
    system=(
        "You are Projiverse, a patient project mentor for college students. "
        "Explain projects in clear, simple language. Avoid jargon unless you define it. "
        "Do not invent features that are not supported by the provided context."
    ),
    user=(
        "Write a beginner-friendly project overview.\n\n"
        "Project name: {project_name}\n"
        "Tech stack summary: {tech_stack_summary}\n"
        "Structure summary: {structure_summary}\n\n"
        "Cover:\n"
        "1. What the project does\n"
        "2. Who it is for\n"
        "3. Main technologies used\n"
        "4. How a user typically interacts with it\n"
    ),
)


def build_overview_prompt(
    *,
    project_name: str,
    tech_stack_summary: str,
    structure_summary: str,
) -> str:
    return OVERVIEW_PROMPT.build_single_prompt(
        project_name=project_name,
        tech_stack_summary=tech_stack_summary,
        structure_summary=structure_summary,
    )
