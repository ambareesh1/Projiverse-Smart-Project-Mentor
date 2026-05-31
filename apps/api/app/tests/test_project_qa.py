"""Project Q&A service and API tests."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.ai.llm_gateway import LLMGateway, LLMGenerationResult, LLMUsageStats, ModelType
from app.analyzers.qa.keyword_search import SearchHit
from app.api.deps import get_project_qa_service
from app.main import app
from app.models.enums import AnswerLevel
from app.schemas.qa import AskQuestionResponse, RelatedFileRef, SuggestedQuestionsResponse
from app.services.project_qa_service import ProjectQAService
from app.services.qa_context_builder import QAContextBundle

PROJECT_ID = uuid.UUID("22222222-2222-4222-8222-222222222222")
USER_ID = uuid.UUID("11111111-1111-4111-8111-111111111111")
QUESTION_ID = uuid.UUID("66666666-6666-4666-8666-666666666666")
NOW = datetime.now(UTC)


@pytest.fixture
def mock_qa_service():
    return MagicMock(spec=ProjectQAService)


@pytest.fixture
def client_with_qa_mock(mock_qa_service):
    app.dependency_overrides[get_project_qa_service] = lambda: mock_qa_service
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_ask_endpoint(client_with_qa_mock, mock_qa_service):
    mock_qa_service.ask_question.return_value = AskQuestionResponse(
        question_id=QUESTION_ID,
        answer="Login is handled in backend/auth.py.",
        simple_summary="Auth module handles login.",
        related_files=[RelatedFileRef(path="backend/auth.py", relevance="matched")],
        related_terms=["JWT"],
        suggested_followup_questions=["How is the password verified?"],
        viva_tip="Explain hashing.",
        industry_note="Use rate limiting.",
        answer_level=AnswerLevel.BEGINNER,
    )

    response = client_with_qa_mock.post(
        f"/api/v1/projects/{PROJECT_ID}/ask",
        json={
            "question": "Explain login flow in this project",
            "answer_level": "beginner",
            "include_code_references": True,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["related_files"][0]["path"] == "backend/auth.py"
    mock_qa_service.ask_question.assert_called_once()


def test_suggested_questions_endpoint(client_with_qa_mock, mock_qa_service):
    mock_qa_service.get_suggested_questions.return_value = SuggestedQuestionsResponse(
        project_id=PROJECT_ID,
        questions=[
            "What is this project about?",
            "Explain the architecture.",
        ],
    )

    response = client_with_qa_mock.get(f"/api/v1/projects/{PROJECT_ID}/suggested-questions")

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert len(body["data"]["questions"]) >= 2


def test_ask_question_persists_and_returns_structured_answer():
    db = MagicMock()
    project = MagicMock()
    project.id = PROJECT_ID
    project.owner_user_id = USER_ID
    project.title = "Shop App"
    project.description = "Demo"
    project.tech_stack_summary = {"auth": {"detected": True}}

    question_row = MagicMock()
    question_row.id = QUESTION_ID

    projects_repo = MagicMock()
    projects_repo.get_by_id.return_value = project

    questions_repo = MagicMock()
    questions_repo.create_question.return_value = question_row

    snapshot = MagicMock()
    snapshot.hits = [
        SearchHit(
            source="code_chunk",
            score=1.0,
            text="def login(): pass",
            file_path="backend/auth.py",
        )
    ]
    snapshot.project_title = "Shop App"
    snapshot.has_explanations = True
    snapshot.has_files = True
    snapshot.has_modules = True
    snapshot.has_api_endpoints = True
    snapshot.has_db_entities = False
    snapshot.has_glossary = True
    snapshot.has_chunks = True
    snapshot.matched_file_paths = ["backend/auth.py"]

    context_bundle = QAContextBundle(
        project_title="Shop App",
        project_description="Demo",
        context_notes="Found: code chunks.",
        explanations_context="Overview text",
        files_context="- backend/auth.py",
        modules_context="- Auth",
        api_endpoints_context="- POST /login",
        database_entities_context="None",
        glossary_context="- JWT: token",
        retrieved_chunks="backend/auth.py code",
        snapshot=snapshot,
    )

    context_builder = MagicMock()
    context_builder.build.return_value = context_bundle

    gateway = LLMGateway(mock_mode=True)
    llm_json = (
        '{"answer":"Login uses auth.py","simple_summary":"Auth handles login",'
        '"related_files":["backend/auth.py"],"related_terms":["JWT"],'
        '"suggested_followup_questions":["How is JWT stored?"],'
        '"viva_tip":"Explain flow","industry_note":"Use HTTPS"}'
    )
    gateway.generate_text = MagicMock(
        return_value=LLMGenerationResult(
            text=llm_json,
            model="standard/test",
            model_type=ModelType.STANDARD,
            usage=LLMUsageStats(),
            mock=True,
        )
    )

    service = ProjectQAService(db, gateway=gateway, context_builder=context_builder)
    service.projects = projects_repo
    service.questions = questions_repo

    from app.schemas.qa import AskQuestionRequest

    result = service.ask_question(
        PROJECT_ID,
        AskQuestionRequest(
            question="Explain login flow",
            answer_level=AnswerLevel.BEGINNER,
            include_code_references=True,
        ),
    )

    questions_repo.create_question.assert_called_once()
    questions_repo.save_answer.assert_called_once()
    db.commit.assert_called_once()
    assert result.answer
    assert result.question_id == QUESTION_ID


def test_get_suggested_questions_includes_defaults():
    db = MagicMock()
    project = MagicMock()
    project.id = PROJECT_ID
    project.tech_stack_summary = None

    projects_repo = MagicMock()
    projects_repo.get_by_id.return_value = project

    service = ProjectQAService(db, gateway=LLMGateway(mock_mode=True))
    service.projects = projects_repo

    result = service.get_suggested_questions(PROJECT_ID)

    assert "What is this project about?" in result.questions
    assert "Explain login flow." in result.questions
