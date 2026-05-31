"""On-demand voice explanation generation with caching."""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import (
    ExplanationNotFoundError,
    ProjectNotFoundError,
    VoiceNotConfiguredError,
)
from app.core.logging import get_logger
from app.integrations.elevenlabs_client import ElevenLabsClient, get_elevenlabs_client
from app.models.project_content import ProjectAudioAsset, ProjectExplanation
from app.repositories.project_child_repository import (
    ProjectAudioAssetRepository,
    ProjectExplanationRepository,
)
from app.repositories.project_repository import ProjectRepository
from app.schemas.voice import VoiceExplanationRequest, VoiceExplanationResponse
from app.services.voice_script_builder import build_voice_script, estimate_duration_seconds
from app.storage.audio_storage import AudioStorage, get_audio_storage

logger = get_logger(__name__)


class VoiceExplanationService:
    def __init__(
        self,
        db: Session,
        *,
        tts_client: ElevenLabsClient | None = None,
        audio_storage: AudioStorage | None = None,
    ) -> None:
        self.db = db
        self.projects = ProjectRepository(db)
        self.explanations = ProjectExplanationRepository(db)
        self.audio_assets = ProjectAudioAssetRepository(db)
        self.tts_client = tts_client or get_elevenlabs_client()
        self.audio_storage = audio_storage or get_audio_storage()

    def generate_voice(
        self,
        project_id: uuid.UUID,
        explanation_id: uuid.UUID,
        request: VoiceExplanationRequest,
    ) -> VoiceExplanationResponse:
        if not self.projects.get_by_id(project_id):
            raise ProjectNotFoundError(str(project_id))

        explanation = self.explanations.get_by_id(explanation_id)
        if explanation is None or explanation.project_id != project_id:
            raise ExplanationNotFoundError(str(explanation_id))

        if request.voice_provider != "elevenlabs":
            raise VoiceNotConfiguredError(
                f"Voice provider '{request.voice_provider}' is not supported yet."
            )

        cached = self.audio_assets.find_cached(
            explanation_id=explanation_id,
            voice_provider=request.voice_provider,
            voice_model=request.voice_model,
            language=request.language,
        )
        if cached is not None:
            return self._to_response(cached, from_cache=True)

        if not settings.elevenlabs_api_key and not settings.voice_mock_mode:
            raise VoiceNotConfiguredError(
                "Voice is not configured. Set ELEVENLABS_API_KEY to enable on-demand audio."
            )

        script = build_voice_script(
            explanation,
            voice_style=request.voice_style,
            max_words=settings.voice_max_script_words,
        )
        word_count = len(script.split())
        duration_seconds = estimate_duration_seconds(word_count)

        audio_bytes = self.tts_client.synthesize(
            script,
            model=request.voice_model,
        )

        asset_id = uuid.uuid4()
        relative_path = self.audio_storage.save_audio(
            project_id=project_id,
            explanation_id=explanation_id,
            asset_id=asset_id,
            data=audio_bytes,
        )
        audio_url = self._build_public_url(relative_path)

        asset = ProjectAudioAsset(
            id=asset_id,
            project_id=project_id,
            explanation_id=explanation_id,
            voice_provider=request.voice_provider,
            voice_model=request.voice_model,
            language=request.language,
            script_text=script,
            audio_url=audio_url,
            duration_seconds=duration_seconds,
        )
        self.audio_assets.create(asset)
        self.db.commit()
        self.db.refresh(asset)

        logger.info(
            "voice_asset_created",
            project_id=str(project_id),
            explanation_id=str(explanation_id),
            duration_seconds=duration_seconds,
        )

        return self._to_response(asset, from_cache=False)

    def _build_public_url(self, relative_path: str) -> str:
        base = settings.api_public_base_url.rstrip("/")
        prefix = settings.api_v1_prefix.rstrip("/")
        return f"{base}{prefix}/media/{relative_path}"

    def _to_response(
        self,
        asset: ProjectAudioAsset,
        *,
        from_cache: bool,
    ) -> VoiceExplanationResponse:
        return VoiceExplanationResponse(
            id=asset.id,
            created_at=asset.created_at,
            project_id=asset.project_id,
            explanation_id=asset.explanation_id or uuid.UUID(int=0),
            voice_provider=asset.voice_provider,
            voice_model=asset.voice_model,
            language=asset.language,
            script_text=asset.script_text,
            audio_url=asset.audio_url,
            duration_seconds=asset.duration_seconds,
            from_cache=from_cache,
        )
