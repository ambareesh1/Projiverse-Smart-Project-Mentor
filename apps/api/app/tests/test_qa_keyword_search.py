"""Keyword search engine tests."""

from __future__ import annotations

from app.analyzers.qa.keyword_search import (
    KeywordSearchEngine,
    extract_path_hints,
    score_text,
    tokenize,
)


def test_tokenize_skips_stop_words():
    tokens = tokenize("Explain the login flow in backend")
    assert "login" in tokens
    assert "backend" in tokens
    assert "the" not in tokens


def test_extract_path_hints():
    hints = extract_path_hints("Check backend/auth.py for login logic")
    assert "backend/auth.py" in hints


def test_keyword_search_ranks_login_chunks():
    engine = KeywordSearchEngine(min_score=0.1)
    hits = engine.search(
        "Explain login flow",
        explanations=[
            ("overview", "Overview", "This is a todo app with tasks."),
            ("architecture", "Architecture", "Login uses JWT authentication."),
        ],
        chunks=[
            ("backend/auth.py", "def login(user, password): verify credentials", 1, 20),
            ("frontend/App.tsx", "export default function App() { return <div /> }", 1, 5),
        ],
        modules=[("Auth", "Handles user login and tokens")],
        api_endpoints=["POST /api/login (handler: login, file: backend/auth.py)"],
        db_entities=["User (model, file: backend/models.py)"],
        glossary_terms=[("JWT", "JSON Web Token used for authentication")],
    )

    assert hits
    assert hits[0].source in {"code_chunk", "glossary", "explanation", "api_endpoint"}
    chunk_paths = [hit.file_path for hit in hits if hit.file_path]
    assert "backend/auth.py" in chunk_paths or any("login" in hit.text.lower() for hit in hits)


def test_score_text_zero_when_no_overlap():
    assert score_text({"login"}, "completely unrelated content") == 0.0
