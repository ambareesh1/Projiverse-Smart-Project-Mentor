"""LLM gateway tests using mock mode."""

from __future__ import annotations

from unittest.mock import MagicMock

import httpx
import pytest

from app.ai.llm_gateway import LLMGateway, ModelType
from app.ai.prompts import PROMPT_REGISTRY, build_overview_prompt, build_qa_prompt
from app.core.exceptions import LLMConfigurationError, LLMGatewayError
from app.models.enums import AnswerLevel


@pytest.fixture
def mock_gateway() -> LLMGateway:
    return LLMGateway(
        api_key="test-key",
        mock_mode=True,
        cheap_model="cheap/test",
        standard_model="standard/test",
        strong_model="strong/test",
    )


def test_mock_mode_returns_deterministic_response(mock_gateway):
    prompt = "Explain this project."
    first = mock_gateway.generate_text(prompt, model_type=ModelType.STANDARD)
    second = mock_gateway.generate_text(prompt, model_type=ModelType.STANDARD)

    assert first.mock is True
    assert first.text == second.text
    assert "[MOCK:standard]" in first.text
    assert first.model == "standard/test"
    assert first.usage.total_tokens > 0


def test_mock_mode_differs_by_model_type(mock_gateway):
    prompt = "Same prompt."
    cheap = mock_gateway.generate_text(prompt, model_type=ModelType.CHEAP)
    strong = mock_gateway.generate_text(prompt, model_type=ModelType.STRONG)

    assert cheap.text != strong.text
    assert cheap.model == "cheap/test"
    assert strong.model == "strong/test"


def test_cumulative_usage_tracking(mock_gateway):
    mock_gateway.generate_text("one", model_type=ModelType.CHEAP)
    mock_gateway.generate_text("two", model_type=ModelType.STANDARD)

    assert mock_gateway.cumulative_usage.request_count == 2
    assert mock_gateway.cumulative_usage.total_tokens > 0


def test_live_mode_requires_api_key():
    gateway = LLMGateway(api_key=None, mock_mode=False)

    with pytest.raises(LLMConfigurationError):
        gateway.generate_text("hello")


def test_live_mode_success_with_mocked_http():
    gateway = LLMGateway(
        api_key="secret-key",
        mock_mode=False,
        max_retries=1,
        retry_base_delay_seconds=0,
    )
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "choices": [{"message": {"content": "Generated answer."}}],
        "usage": {"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30},
    }

    mock_client = MagicMock()
    mock_client.post.return_value = mock_response
    gateway._http_client = mock_client

    result = gateway.generate_text("What is this project?", model_type=ModelType.STANDARD)

    assert result.text == "Generated answer."
    assert result.mock is False
    assert result.usage.total_tokens == 30
    mock_client.post.assert_called_once()
    call_kwargs = mock_client.post.call_args.kwargs
    assert "Authorization" in call_kwargs["headers"]
    assert call_kwargs["headers"]["Authorization"] == "Bearer secret-key"
    assert call_kwargs["json"]["messages"][0]["content"] == "What is this project?"


def test_live_mode_retries_transient_errors():
    gateway = LLMGateway(
        api_key="secret-key",
        mock_mode=False,
        max_retries=3,
        retry_base_delay_seconds=0,
    )

    transient = MagicMock()
    transient.status_code = 503
    success = MagicMock()
    success.status_code = 200
    success.json.return_value = {
        "choices": [{"message": {"content": "After retry."}}],
        "usage": {"prompt_tokens": 5, "completion_tokens": 5, "total_tokens": 10},
    }

    mock_client = MagicMock()
    mock_client.post.side_effect = [transient, success]
    gateway._http_client = mock_client

    result = gateway.generate_text("retry me")

    assert result.text == "After retry."
    assert mock_client.post.call_count == 2


def test_live_mode_raises_after_exhausted_retries():
    gateway = LLMGateway(
        api_key="secret-key",
        mock_mode=False,
        max_retries=2,
        retry_base_delay_seconds=0,
    )

    transient = MagicMock()
    transient.status_code = 502

    mock_client = MagicMock()
    mock_client.post.return_value = transient
    gateway._http_client = mock_client

    with pytest.raises(LLMGatewayError):
        gateway.generate_text("fail")


def test_live_mode_handles_timeout_with_retry():
    gateway = LLMGateway(
        api_key="secret-key",
        mock_mode=False,
        max_retries=2,
        retry_base_delay_seconds=0,
    )

    success = MagicMock()
    success.status_code = 200
    success.json.return_value = {
        "choices": [{"message": {"content": "Recovered."}}],
        "usage": {"total_tokens": 8},
    }

    mock_client = MagicMock()
    mock_client.post.side_effect = [httpx.TimeoutException("timeout"), success]
    gateway._http_client = mock_client

    result = gateway.generate_text("timeout then success")
    assert result.text == "Recovered."


def test_logging_does_not_include_prompt_or_secret(mock_gateway, capsys):
    secret_gateway = LLMGateway(api_key="super-secret-key", mock_mode=True)
    secret = "super-secret-key"
    prompt = "This prompt must not appear in logs."

    secret_gateway.generate_text(prompt)

    captured = capsys.readouterr().out
    assert secret not in captured
    assert prompt not in captured


def test_all_prompt_templates_registered():
    expected = {"overview", "basics", "architecture", "glossary", "diagrams", "viva", "qa"}
    assert set(PROMPT_REGISTRY) == expected


def test_overview_prompt_renders():
    prompt = build_overview_prompt(
        project_name="Shop App",
        tech_stack_summary="React + FastAPI + PostgreSQL",
        structure_summary="frontend/ and backend/ folders",
    )
    assert "Shop App" in prompt
    assert "React + FastAPI + PostgreSQL" in prompt


def test_qa_prompt_renders_with_context():
    prompt = build_qa_prompt(
        project_name="Shop App",
        project_description="A demo shop",
        question="Where is login handled?",
        answer_level=AnswerLevel.BEGINNER,
        include_code_references=True,
        context_notes="Found: code chunks.",
        explanations_context="Overview: shop app",
        files_context="- backend/auth.py",
        modules_context="- Auth module",
        api_endpoints_context="- POST /login",
        database_entities_context="- User model",
        glossary_context="- JWT: token format",
        retrieved_chunks="backend/auth.py: def login(...)",
    )
    assert "login handled" in prompt
    assert "backend/auth.py" in prompt


def test_prompt_build_messages():
    template = PROMPT_REGISTRY["basics"]
    messages = template.build_messages(
        project_name="Demo",
        tech_stack_summary="Python",
        languages="Python",
    )
    assert messages[0]["role"] == "system"
    assert messages[1]["role"] == "user"
    assert "Demo" in messages[1]["content"]
