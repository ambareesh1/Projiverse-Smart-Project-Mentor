"""Match glossary terms in explanation text for frontend highlighting."""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.models.project_content import ProjectGlossaryTerm

# Skip very short canonical words that cause noisy matches.
_MIN_TERM_LENGTH = 3
_MAX_HIGHLIGHTS = 40


@dataclass
class HighlightMatch:
    term_id: str
    term: str
    start: int
    end: int
    simple_meaning: str
    resource_url: str | None


def find_highlight_matches(
    text: str,
    glossary_terms: list[ProjectGlossaryTerm],
) -> list[HighlightMatch]:
    """
    Find meaningful glossary term occurrences in explanation text.

    Longer terms are matched first to avoid partial overlaps (e.g. REST API vs API).
    """
    if not text or not glossary_terms:
        return []

    eligible = [
        term
        for term in glossary_terms
        if len(term.term.strip()) >= _MIN_TERM_LENGTH
    ]
    eligible.sort(key=lambda item: len(item.term), reverse=True)

    matches: list[HighlightMatch] = []
    occupied: list[tuple[int, int]] = []

    for glossary_term in eligible:
        if len(matches) >= _MAX_HIGHLIGHTS:
            break

        pattern = re.compile(rf"\b{re.escape(glossary_term.term)}\b", re.IGNORECASE)
        for found in pattern.finditer(text):
            start, end = found.start(), found.end()
            if _overlaps(start, end, occupied):
                continue
            matches.append(
                HighlightMatch(
                    term_id=str(glossary_term.id),
                    term=glossary_term.term,
                    start=start,
                    end=end,
                    simple_meaning=glossary_term.simple_meaning,
                    resource_url=glossary_term.resource_url,
                ),
            )
            occupied.append((start, end))

    matches.sort(key=lambda item: item.start)
    return matches


def _overlaps(start: int, end: int, occupied: list[tuple[int, int]]) -> bool:
    return any(start < occ_end and end > occ_start for occ_start, occ_end in occupied)
