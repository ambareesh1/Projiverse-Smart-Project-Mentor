"""Viva / oral exam preparation prompt."""

from __future__ import annotations

from app.ai.prompts.base import PromptTemplate

VIVA_PROMPT = PromptTemplate(
    name="viva",
    description="Common viva questions and model answers for the project.",
    system=(
        "You are Projiverse, preparing a student for a project viva. "
        "Questions should match typical college oral exams. "
        "Answers should be concise but complete enough to speak aloud."
    ),
    user=(
        "Prepare viva questions and answers for this project.\n\n"
        "Project name: {project_name}\n"
        "Overview: {overview_summary}\n"
        "Tech stack: {tech_stack_summary}\n"
        "Architecture: {architecture_summary}\n\n"
        "Provide 8-12 Q&A pairs covering:\n"
        "- Project purpose and scope\n"
        "- Technology choices\n"
        "- Architecture and data flow\n"
        "- Database design (if any)\n"
        "- Challenges and improvements\n"
    ),
)


def build_viva_prompt(
    *,
    project_name: str,
    overview_summary: str,
    tech_stack_summary: str,
    architecture_summary: str,
) -> str:
    return VIVA_PROMPT.build_single_prompt(
        project_name=project_name,
        overview_summary=overview_summary,
        tech_stack_summary=tech_stack_summary,
        architecture_summary=architecture_summary,
    )
