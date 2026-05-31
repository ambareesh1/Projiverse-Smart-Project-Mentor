"""Q&A parser tests."""

from __future__ import annotations

import uuid

from app.ai.qa_parser import QAContextSnapshot, match_files_in_question, parse_qa_response
from app.analyzers.qa.keyword_search import SearchHit
from app.models.enums import AnswerLevel

QUESTION_ID = uuid.UUID("66666666-6666-4666-8666-666666666666")


def _snapshot(**overrides) -> QAContextSnapshot:
    defaults = {
        "project_title": "Shop App",
        "hits": [
            SearchHit(
                source="code_chunk",
                score=0.8,
                text="def login(): pass",
                file_path="backend/auth.py",
                title="backend/auth.py",
            ),
            SearchHit(
                source="glossary",
                score=0.5,
                text="Token format",
                title="JWT",
            ),
        ],
        "has_explanations": True,
        "has_files": True,
        "has_modules": True,
        "has_api_endpoints": True,
        "has_db_entities": False,
        "has_glossary": True,
        "has_chunks": True,
        "matched_file_paths": ["backend/auth.py"],
    }
    defaults.update(overrides)
    return QAContextSnapshot(**defaults)


def test_parse_qa_response_from_json():
    payload = """
    {
      "answer": "Login starts in backend/auth.py.",
      "simple_summary": "Login is handled in auth.py.",
      "related_files": ["backend/auth.py"],
      "related_terms": ["JWT"],
      "suggested_followup_questions": ["How is the token stored?"],
      "viva_tip": "Explain password hashing.",
      "industry_note": "Use HTTPS and rate limiting."
    }
    """
    result = parse_qa_response(
        payload,
        question="Explain login flow",
        answer_level=AnswerLevel.BEGINNER,
        question_id=QUESTION_ID,
        context=_snapshot(),
    )

    assert result.answer.startswith("Login starts")
    assert result.related_files[0].path == "backend/auth.py"
    assert "JWT" in result.related_terms
    assert result.viva_tip == "Explain password hashing."


def test_parse_qa_response_mock_mode():
    result = parse_qa_response(
        "[MOCK:standard] sample",
        question="Explain login flow",
        answer_level=AnswerLevel.VIVA,
        question_id=QUESTION_ID,
        context=_snapshot(),
    )

    assert "Mock answer" in result.answer
    assert result.viva_tip
    assert result.context_notes


def test_match_files_in_question():
    paths = ["backend/auth.py", "frontend/App.tsx"]
    matched = match_files_in_question("What does backend/auth.py do?", paths)
    assert matched == ["backend/auth.py"]
