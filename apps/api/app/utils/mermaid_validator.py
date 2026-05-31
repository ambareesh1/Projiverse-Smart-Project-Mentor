"""Basic Mermaid syntax validation before persisting diagrams."""

from __future__ import annotations

import re

_VALID_HEADERS = (
    "flowchart",
    "graph",
    "sequencediagram",
    "erdiagram",
    "classdiagram",
    "statediagram",
    "gantt",
    "pie",
    "journey",
)

_FORBIDDEN_PATTERNS = (
    re.compile(r"```"),  # nested fences
    re.compile(r"<\s*script", re.IGNORECASE),
)


def validate_mermaid(code: str) -> tuple[bool, str | None]:
    """
    Validate basic Mermaid syntax.

    Returns (is_valid, error_message).
    """
    stripped = code.strip()
    if not stripped:
        return False, "Diagram code is empty"

    lines = [line.rstrip() for line in stripped.splitlines() if line.strip()]
    if not lines:
        return False, "Diagram code is empty"

    header = lines[0].strip().lower().split()[0]
    if header not in _VALID_HEADERS:
        return False, f"Unsupported or missing Mermaid diagram type: {lines[0]}"

    for pattern in _FORBIDDEN_PATTERNS:
        if pattern.search(stripped):
            return False, "Diagram contains forbidden content"

    if not _balanced_delimiters(stripped, "(", ")"):
        return False, "Unbalanced parentheses in diagram"
    if not _balanced_delimiters(stripped, "[", "]"):
        return False, "Unbalanced square brackets in diagram"
    if header != "erdiagram" and not _balanced_delimiters(stripped, "{", "}"):
        return False, "Unbalanced curly braces in diagram"

    if len(lines) < 2:
        return False, "Diagram must include at least one relationship or node definition"

    return True, None


def sanitize_mermaid(code: str) -> str:
    """Normalize whitespace and strip accidental markdown fences."""
    text = code.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:mermaid)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    return text.strip()


def _balanced_delimiters(text: str, open_char: str, close_char: str) -> bool:
    depth = 0
    for char in text:
        if char == open_char:
            depth += 1
        elif char == close_char:
            depth -= 1
            if depth < 0:
                return False
    return depth == 0
