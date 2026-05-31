"""Voice explanation request/response schemas."""

from __future__ import annotations

from uuid import UUID

from pydantic import Field

from app.schemas.common import CreatedAtReadMixin, SchemaBase, UUIDReadMixin


class VoiceExplanationRequest(SchemaBase):
    voice_provider: str = Field(default="elevenlabs", max_length=64)
    voice_model: str = Field(default="default", max_length=128)
    language: str = Field(default="en", max_length=16)
    voice_style: str = Field(default="mentor", max_length=64)


class VoiceExplanationResponse(UUIDReadMixin, CreatedAtReadMixin):
    project_id: UUID
    explanation_id: UUID
    voice_provider: str
    voice_model: str
    language: str
    script_text: str
    audio_url: str
    duration_seconds: float | None
    from_cache: bool = False
