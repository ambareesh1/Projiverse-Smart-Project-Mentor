"""Architecture explanation prompt."""

from __future__ import annotations

from app.ai.prompts.base import PromptTemplate

ARCHITECTURE_PROMPT = PromptTemplate(
    name="architecture",
    description="System architecture and module interaction explanation.",
    system=(
        "You are Projiverse, explaining software architecture to college students. "
        "Describe how frontend, backend, database, and other modules connect. "
        "Base your explanation only on the provided analysis context."
    ),
    user=(
        "Explain the architecture of this project.\n\n"
        "Project name: {project_name}\n"
        "Modules: {modules_summary}\n"
        "API endpoints summary: {api_summary}\n"
        "Database entities summary: {db_summary}\n\n"
        "Cover:\n"
        "1. Major layers or modules\n"
        "2. Request/data flow from user to database and back\n"
        "3. Key integration points\n"
        "4. One beginner analogy for the whole system\n"
    ),
)


def build_architecture_prompt(
    *,
    project_name: str,
    modules_summary: str,
    api_summary: str,
    db_summary: str,
) -> str:
    return ARCHITECTURE_PROMPT.build_single_prompt(
        project_name=project_name,
        modules_summary=modules_summary,
        api_summary=api_summary,
        db_summary=db_summary,
    )
