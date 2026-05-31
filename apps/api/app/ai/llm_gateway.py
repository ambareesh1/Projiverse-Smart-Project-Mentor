"""OpenRouter LLM gateway with retry, mock mode, and usage tracking."""

from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

import httpx

from app.core.config import settings
from app.core.exceptions import LLMConfigurationError, LLMGatewayError
from app.core.logging import get_logger

logger = get_logger(__name__)

_OPENROUTER_CHAT_PATH = "/chat/completions"
_TRANSIENT_STATUS_CODES = frozenset({408, 429, 500, 502, 503, 504})


class ModelType(StrEnum):
    CHEAP = "cheap"
    STANDARD = "standard"
    STRONG = "strong"


@dataclass
class LLMUsageStats:
    """Token and cost tracking placeholders for future billing/analytics."""

    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    estimated_cost_usd: float = 0.0
    request_count: int = 0

    def record(
        self,
        *,
        prompt_tokens: int | None,
        completion_tokens: int | None,
        total_tokens: int | None,
        estimated_cost_usd: float | None = None,
    ) -> None:
        self.prompt_tokens += prompt_tokens or 0
        self.completion_tokens += completion_tokens or 0
        self.total_tokens += total_tokens or 0
        if estimated_cost_usd is not None:
            self.estimated_cost_usd += estimated_cost_usd
        self.request_count += 1


@dataclass
class LLMGenerationResult:
    text: str
    model: str
    model_type: ModelType
    usage: LLMUsageStats
    mock: bool = False
    latency_ms: float = 0.0


@dataclass
class LLMGateway:
    """
    Gateway for OpenRouter chat completions.

    Never logs prompt content or API keys. Supports deterministic mock mode
    for tests via ``AI_MOCK_MODE=true``.
    """

    api_key: str | None = None
    base_url: str = settings.openrouter_base_url
    cheap_model: str = settings.cheap_model
    standard_model: str = settings.standard_model
    strong_model: str = settings.strong_model
    mock_mode: bool = settings.ai_mock_mode
    timeout_seconds: float = settings.llm_timeout_seconds
    max_retries: int = settings.llm_max_retries
    retry_base_delay_seconds: float = settings.llm_retry_base_delay_seconds
    app_title: str = settings.app_name
    http_referer: str = settings.openrouter_http_referer
    _http_client: httpx.Client | None = field(default=None, repr=False)
    cumulative_usage: LLMUsageStats = field(default_factory=LLMUsageStats, repr=False)

    def generate_text(
        self,
        prompt: str,
        *,
        model_type: ModelType | str = ModelType.STANDARD,
        temperature: float = 0.2,
        max_tokens: int = 3000,
    ) -> LLMGenerationResult:
        resolved_type = ModelType(model_type)
        model = self._resolve_model(resolved_type)
        prompt_length = len(prompt)

        logger.info(
            "llm_generate_started",
            model_type=resolved_type.value,
            model=model,
            prompt_length=prompt_length,
            max_tokens=max_tokens,
            temperature=temperature,
            mock_mode=self.mock_mode,
        )

        started = time.perf_counter()

        if self.mock_mode:
            result = self._generate_mock(prompt, model=model, model_type=resolved_type)
        else:
            result = self._generate_live(
                prompt,
                model=model,
                model_type=resolved_type,
                temperature=temperature,
                max_tokens=max_tokens,
            )

        result.latency_ms = (time.perf_counter() - started) * 1000
        self.cumulative_usage.record(
            prompt_tokens=result.usage.prompt_tokens,
            completion_tokens=result.usage.completion_tokens,
            total_tokens=result.usage.total_tokens,
            estimated_cost_usd=result.usage.estimated_cost_usd,
        )

        logger.info(
            "llm_generate_completed",
            model_type=resolved_type.value,
            model=model,
            prompt_length=prompt_length,
            completion_tokens=result.usage.completion_tokens,
            total_tokens=result.usage.total_tokens,
            latency_ms=round(result.latency_ms, 2),
            mock=result.mock,
        )
        return result

    def close(self) -> None:
        if self._http_client is not None:
            self._http_client.close()
            self._http_client = None

    def _resolve_model(self, model_type: ModelType) -> str:
        mapping = {
            ModelType.CHEAP: self.cheap_model,
            ModelType.STANDARD: self.standard_model,
            ModelType.STRONG: self.strong_model,
        }
        return mapping[model_type]

    def _generate_mock(
        self,
        prompt: str,
        *,
        model: str,
        model_type: ModelType,
    ) -> LLMGenerationResult:
        digest = hashlib.sha256(f"{model_type.value}:{prompt}".encode()).hexdigest()[:16]
        prompt_tokens = max(1, len(prompt.split()) // 4)
        completion_tokens = 120
        text = (
            f"[MOCK:{model_type.value}] Deterministic response {digest}. "
            f"Generated for testing without calling OpenRouter."
        )
        usage = LLMUsageStats(
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens,
            estimated_cost_usd=0.0,
            request_count=1,
        )
        return LLMGenerationResult(
            text=text,
            model=model,
            model_type=model_type,
            usage=usage,
            mock=True,
        )

    def _generate_live(
        self,
        prompt: str,
        *,
        model: str,
        model_type: ModelType,
        temperature: float,
        max_tokens: int,
    ) -> LLMGenerationResult:
        if not self.api_key and not settings.openrouter_api_key:
            raise LLMConfigurationError("OpenRouter API key is not configured")

        api_key = self.api_key or settings.openrouter_api_key or ""
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": self.http_referer,
            "X-Title": self.app_title,
        }

        response_data = self._post_with_retry(payload, headers)
        text = self._extract_text(response_data)
        usage_data = response_data.get("usage") or {}

        usage = LLMUsageStats(
            prompt_tokens=usage_data.get("prompt_tokens"),
            completion_tokens=usage_data.get("completion_tokens"),
            total_tokens=usage_data.get("total_tokens"),
            estimated_cost_usd=self._estimate_cost_placeholder(usage_data),
            request_count=1,
        )
        return LLMGenerationResult(
            text=text,
            model=model,
            model_type=model_type,
            usage=usage,
            mock=False,
        )

    def _post_with_retry(self, payload: dict[str, Any], headers: dict[str, str]) -> dict[str, Any]:
        last_error: Exception | None = None
        url = f"{self.base_url.rstrip('/')}{_OPENROUTER_CHAT_PATH}"

        for attempt in range(1, self.max_retries + 1):
            try:
                response = self._get_client().post(url, json=payload, headers=headers)
                if response.status_code in _TRANSIENT_STATUS_CODES:
                    raise LLMGatewayError(
                        f"OpenRouter transient error: HTTP {response.status_code}",
                        details={"status_code": response.status_code, "attempt": attempt},
                    )
                if response.status_code >= 400:
                    raise LLMGatewayError(
                        f"OpenRouter request failed: HTTP {response.status_code}",
                        details={"status_code": response.status_code},
                    )
                return response.json()
            except (httpx.TimeoutException, httpx.NetworkError, LLMGatewayError) as exc:
                last_error = exc
                if attempt >= self.max_retries:
                    break
                delay = self.retry_base_delay_seconds * (2 ** (attempt - 1))
                logger.warning(
                    "llm_generate_retry",
                    attempt=attempt,
                    max_retries=self.max_retries,
                    delay_seconds=delay,
                    error_type=type(exc).__name__,
                )
                time.sleep(delay)

        message = "OpenRouter request failed after retries"
        if isinstance(last_error, LLMGatewayError):
            raise last_error
        if last_error is not None:
            raise LLMGatewayError(message) from last_error
        raise LLMGatewayError(message)

    def _get_client(self) -> httpx.Client:
        if self._http_client is None:
            self._http_client = httpx.Client(timeout=self.timeout_seconds)
        return self._http_client

    @staticmethod
    def _extract_text(response_data: dict[str, Any]) -> str:
        choices = response_data.get("choices") or []
        if not choices:
            raise LLMGatewayError("OpenRouter returned no choices")
        message = choices[0].get("message") or {}
        content = message.get("content")
        if not content:
            raise LLMGatewayError("OpenRouter returned empty content")
        return str(content)

    @staticmethod
    def _estimate_cost_placeholder(usage_data: dict[str, Any]) -> float:
        """Placeholder until per-model pricing is wired in."""
        total_tokens = usage_data.get("total_tokens") or 0
        return round(total_tokens * 0.000002, 6)


def get_llm_gateway() -> LLMGateway:
    """Factory for a configured gateway instance."""
    return LLMGateway(api_key=settings.openrouter_api_key, mock_mode=settings.ai_mock_mode)
