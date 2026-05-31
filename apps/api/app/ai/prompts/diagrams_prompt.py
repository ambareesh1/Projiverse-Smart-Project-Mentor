"""Mermaid diagram generation prompt."""

from __future__ import annotations

from app.ai.prompts.base import PromptTemplate

DIAGRAMS_PROMPT = PromptTemplate(
    name="diagrams",
    description="Mermaid diagrams for architecture and data flow.",
    system=(
        "You are Projiverse, generating Mermaid diagrams for students. "
        "Output valid Mermaid syntax only inside fenced code blocks. "
        "Keep diagrams readable and label nodes clearly."
    ),
    user=(
        "Generate Mermaid diagrams for this project.\n\n"
        "Project name: {project_name}\n"
        "Architecture context: {architecture_summary}\n"
        "Modules: {modules_summary}\n\n"
        "Provide up to 3 diagrams:\n"
        "1. High-level system diagram\n"
        "2. Request/API flow (if applicable)\n"
        "3. Database/entity relationships (if applicable)\n"
        "Use ```mermaid fenced blocks for each diagram."
    ),
)


def build_diagrams_prompt(
    *,
    project_name: str,
    architecture_summary: str,
    modules_summary: str,
) -> str:
    return DIAGRAMS_PROMPT.build_single_prompt(
        project_name=project_name,
        architecture_summary=architecture_summary,
        modules_summary=modules_summary,
    )
