"""Keyword-based retrieval over project explanations and code chunks."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

_STOP_WORDS = frozenset(
    {
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "can",
        "do",
        "does",
        "for",
        "from",
        "how",
        "i",
        "in",
        "is",
        "it",
        "me",
        "my",
        "of",
        "on",
        "or",
        "that",
        "the",
        "this",
        "to",
        "what",
        "when",
        "where",
        "which",
        "who",
        "why",
        "with",
        "you",
        "your",
    }
)

_TOKEN = re.compile(r"\b[a-zA-Z_][a-zA-Z0-9_./-]*\b")
_PATH_HINT = re.compile(
    r"(?:[\w.-]+/)+[\w.-]+\.\w+|(?:[\w.-]+\.(?:py|js|ts|tsx|jsx|java|go|rb|php|cs|html|css|sql|json|yaml|yml|md))"
)


@dataclass(frozen=True)
class SearchHit:
    source: str
    score: float
    text: str
    file_path: str | None = None
    title: str | None = None
    metadata: dict = field(default_factory=dict)


def tokenize(text: str) -> set[str]:
    tokens: set[str] = set()
    for match in _TOKEN.finditer(text.lower()):
        token = match.group(0)
        if len(token) < 2 or token in _STOP_WORDS:
            continue
        tokens.add(token)
        if "/" in token:
            tokens.add(token.split("/")[-1])
    return tokens


def extract_path_hints(text: str) -> list[str]:
    return list(dict.fromkeys(_PATH_HINT.findall(text)))


def score_text(query_tokens: set[str], text: str) -> float:
    if not query_tokens or not text.strip():
        return 0.0
    text_tokens = tokenize(text)
    if not text_tokens:
        return 0.0
    overlap = query_tokens & text_tokens
    if not overlap:
        return 0.0
    return len(overlap) / len(query_tokens)


@dataclass
class KeywordSearchEngine:
    """Score and rank text sources by keyword overlap with the student question."""

    min_score: float = 0.15
    max_results: int = 12

    def search(
        self,
        question: str,
        *,
        explanations: list[tuple[str, str, str]],
        chunks: list[tuple[str, str, int | None, int | None]],
        modules: list[tuple[str, str]],
        api_endpoints: list[str],
        db_entities: list[str],
        glossary_terms: list[tuple[str, str]],
    ) -> list[SearchHit]:
        query_tokens = tokenize(question)
        path_hints = extract_path_hints(question)
        for hint in path_hints:
            query_tokens.update(tokenize(hint))

        hits: list[SearchHit] = []

        for section_type, title, body in explanations:
            score = score_text(query_tokens, f"{title} {section_type} {body}")
            if score >= self.min_score:
                hits.append(
                    SearchHit(
                        source="explanation",
                        score=score,
                        text=body[:2500],
                        title=title,
                        metadata={"section_type": section_type},
                    )
                )

        for file_path, chunk_text, start_line, end_line in chunks:
            path_score = 0.0
            for hint in path_hints:
                if hint in file_path or file_path.endswith(hint):
                    path_score = 1.0
                    break
            text_score = score_text(query_tokens, f"{file_path} {chunk_text}")
            score = max(path_score, text_score)
            if score >= self.min_score:
                line_ref = ""
                if start_line is not None and end_line is not None:
                    line_ref = f" (lines {start_line}-{end_line})"
                hits.append(
                    SearchHit(
                        source="code_chunk",
                        score=score + (0.25 if path_score else 0.0),
                        text=chunk_text[:2000],
                        file_path=file_path,
                        metadata={"start_line": start_line, "end_line": end_line},
                        title=f"{file_path}{line_ref}",
                    )
                )

        for name, description in modules:
            score = score_text(query_tokens, f"{name} {description or ''}")
            if score >= self.min_score:
                hits.append(
                    SearchHit(
                        source="module",
                        score=score,
                        text=description or name,
                        title=name,
                    )
                )

        for endpoint_text in api_endpoints:
            score = score_text(query_tokens, endpoint_text)
            if score >= self.min_score:
                hits.append(
                    SearchHit(
                        source="api_endpoint",
                        score=score,
                        text=endpoint_text,
                        title=endpoint_text.split(":", 1)[0],
                    )
                )

        for entity_text in db_entities:
            score = score_text(query_tokens, entity_text)
            if score >= self.min_score:
                hits.append(
                    SearchHit(
                        source="database_entity",
                        score=score,
                        text=entity_text,
                        title=entity_text.split("(", 1)[0].strip(),
                    )
                )

        for term, meaning in glossary_terms:
            score = score_text(query_tokens, f"{term} {meaning}")
            if score >= self.min_score or term.lower() in question.lower():
                hits.append(
                    SearchHit(
                        source="glossary",
                        score=max(score, 0.2 if term.lower() in question.lower() else 0.0),
                        text=meaning,
                        title=term,
                    )
                )

        hits.sort(key=lambda hit: hit.score, reverse=True)
        return hits[: self.max_results]
