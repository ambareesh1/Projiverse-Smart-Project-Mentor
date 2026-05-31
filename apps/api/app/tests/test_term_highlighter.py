"""Term highlighter tests."""

from __future__ import annotations

import uuid
from unittest.mock import MagicMock

from app.models.enums import DifficultyLevel
from app.utils.term_highlighter import find_highlight_matches


def _term(name: str) -> MagicMock:
    row = MagicMock()
    row.id = uuid.uuid4()
    row.term = name
    row.simple_meaning = f"Simple meaning of {name}"
    row.resource_url = "https://example.com"
    row.difficulty_level = DifficultyLevel.BEGINNER
    return row


def test_highlights_meaningful_terms_only():
    text = (
        "This project uses a React frontend and FastAPI backend. "
        "The frontend calls the REST API to load data from the database."
    )
    glossary = [
        _term("REST API"),
        _term("API"),
        _term("Frontend"),
        _term("Backend"),
        _term("Database"),
    ]
    matches = find_highlight_matches(text, glossary)

    terms = {match.term for match in matches}
    assert "REST API" in terms
    assert "Frontend" in terms
    assert "Database" in terms
    assert "React" not in terms


def test_avoids_overlapping_matches():
    text = "The REST API exposes endpoints."
    matches = find_highlight_matches(text, [_term("REST API"), _term("API")])

    assert len(matches) == 1
    assert matches[0].term == "REST API"


def test_returns_sorted_by_position():
    text = "Backend and Frontend communicate through an API."
    matches = find_highlight_matches(
        text,
        [_term("Backend"), _term("Frontend"), _term("API")],
    )
    starts = [match.start for match in matches]
    assert starts == sorted(starts)
