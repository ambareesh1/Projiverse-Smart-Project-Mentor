"""Prerequisites and basics learning prompt."""

from __future__ import annotations

from app.ai.prompts.base import PromptTemplate

BASICS_PROMPT = PromptTemplate(
    name="basics",
    description="Foundational concepts a student should learn before diving deeper.",
    system=(
        "You are Projiverse, a project mentor helping students learn prerequisites. "
        "Recommend only concepts genuinely needed for this project. "
        "Order topics from easiest to harder."
    ),
    user=(
        "List the basics a student should learn to understand this project.\n\n"
        "Project name: {project_name}\n"
        "Tech stack summary: {tech_stack_summary}\n"
        "Detected languages: {languages}\n\n"
        "For each topic provide:\n"
        "- Topic name\n"
        "- Why it matters for this project\n"
        "- One simple analogy or example\n"
    ),
)


def build_basics_prompt(
    *,
    project_name: str,
    tech_stack_summary: str,
    languages: str,
) -> str:
    return BASICS_PROMPT.build_single_prompt(
        project_name=project_name,
        tech_stack_summary=tech_stack_summary,
        languages=languages,
    )
