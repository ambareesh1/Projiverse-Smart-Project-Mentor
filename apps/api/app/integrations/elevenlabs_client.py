"""ElevenLabs text-to-speech client."""

from __future__ import annotations

import httpx

from app.core.config import settings
from app.core.exceptions import VoiceNotConfiguredError, VoiceProviderError
from app.core.logging import get_logger

logger = get_logger(__name__)

DEFAULT_ELEVENLABS_MODEL = "eleven_turbo_v2_5"
MODEL_ALIASES = {
    "default": DEFAULT_ELEVENLABS_MODEL,
    "turbo": "eleven_turbo_v2_5",
    "multilingual": "eleven_multilingual_v2",
}


class ElevenLabsClient:
    def __init__(
        self,
        *,
        api_key: str | None = None,
        voice_id: str | None = None,
        timeout_seconds: float = 60.0,
        mock_mode: bool | None = None,
    ) -> None:
        self.api_key = api_key if api_key is not None else settings.elevenlabs_api_key
        self.voice_id = voice_id if voice_id is not None else settings.elevenlabs_default_voice_id
        self.timeout_seconds = timeout_seconds
        self.mock_mode = (
            settings.voice_mock_mode if mock_mode is None else mock_mode
        )

    def synthesize(self, text: str, *, model: str = "default") -> bytes:
        if self.mock_mode or not self.api_key:
            logger.info("elevenlabs_mock_synthesis", chars=len(text))
            return _mock_mp3_bytes()

        if not self.voice_id:
            raise VoiceNotConfiguredError(
                "ElevenLabs voice ID is not configured. Set ELEVENLABS_DEFAULT_VOICE_ID."
            )

        model_id = MODEL_ALIASES.get(model, model)
        url = f"https://api.elevenlabs.io/v1/text-to-speech/{self.voice_id}"
        headers = {
            "xi-api-key": self.api_key,
            "Content-Type": "application/json",
            "Accept": "audio/mpeg",
        }
        payload = {
            "text": text,
            "model_id": model_id,
        }

        try:
            with httpx.Client(timeout=self.timeout_seconds) as client:
                response = client.post(url, headers=headers, json=payload)
                response.raise_for_status()
                return response.content
        except httpx.HTTPStatusError as exc:
            detail = exc.response.text[:500] if exc.response is not None else str(exc)
            logger.warning(
                "elevenlabs_http_error",
                status=exc.response.status_code if exc.response else None,
                detail=detail,
            )
            raise VoiceProviderError(
                "Voice provider failed to generate audio. Please try again later.",
                details={"provider": "elevenlabs", "status": exc.response.status_code},
            ) from exc
        except httpx.RequestError as exc:
            logger.warning("elevenlabs_request_error", error=str(exc))
            raise VoiceProviderError(
                "Could not reach the voice provider. Check your connection and try again.",
                details={"provider": "elevenlabs"},
            ) from exc


def _mock_mp3_bytes() -> bytes:
    """Minimal MP3 frame for local dev/tests without calling ElevenLabs."""
    return (
        b"\xff\xfb\x90\x00"
        b"\x00" * 64
    )


def get_elevenlabs_client() -> ElevenLabsClient:
    return ElevenLabsClient()
