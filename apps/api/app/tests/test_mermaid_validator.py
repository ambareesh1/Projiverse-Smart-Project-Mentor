"""Mermaid validation utility tests."""

from __future__ import annotations

import pytest

from app.utils.mermaid_validator import sanitize_mermaid, validate_mermaid

VALID_FLOWCHART = """\
flowchart LR
    User([Student User])
    Frontend[React Frontend]
    Backend[FastAPI Backend]
    User --> Frontend
    Frontend --> Backend
"""

VALID_SEQUENCE = """\
sequenceDiagram
    actor User as Student
    participant FE as Frontend
    User->>FE: Submit form
    FE-->>User: Show result
"""

VALID_ER = """\
erDiagram
    USER {
        string id
        string email
    }
    ORDER {
        string id
    }
    USER ||--o{ ORDER : places
"""


@pytest.mark.parametrize(
    "code",
    [VALID_FLOWCHART, VALID_SEQUENCE, VALID_ER],
)
def test_validate_valid_diagrams(code):
    valid, error = validate_mermaid(code)
    assert valid is True
    assert error is None


def test_validate_rejects_empty():
    valid, error = validate_mermaid("")
    assert valid is False
    assert error is not None


def test_validate_rejects_invalid_header():
    valid, error = validate_mermaid("notadiagram\n  A --> B")
    assert valid is False
    assert "Unsupported" in (error or "")


def test_validate_rejects_unbalanced_brackets():
    code = "flowchart LR\n    A[Missing bracket\n    A --> B"
    valid, error = validate_mermaid(code)
    assert valid is False


def test_sanitize_strips_fences():
    fenced = "```mermaid\nflowchart LR\n    A --> B\n```"
    cleaned = sanitize_mermaid(fenced)
    assert cleaned.startswith("flowchart")
    assert "```" not in cleaned
