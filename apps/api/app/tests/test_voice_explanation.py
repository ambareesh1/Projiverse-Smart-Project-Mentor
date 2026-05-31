"""Voice explanation service and API tests."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_voice_explanation_service
from app.main import app
from app.models.enums import ExplanationSectionType
from app.models.project_content import ProjectExplanation
from app.schemas.voice import VoiceExplanationRequest, VoiceExplanationResponse
from app.services.voice_explanation_service import VoiceExplanationService
from app.services.voice_script_builder import build_voice_script, estimate_duration_seconds

PROJECT_ID = uuid.UUID("22222222-2222-4222-8222-222222222222")
EXPLANATION_ID = uuid.UUID("33333333-3333-4333-8333-333333333333")


@pytest.fixture
def mock_voice_service():
    return MagicMock(spec=VoiceExplanationService)


@pytest.fixture
def client_with_voice_mock(mock_voice_service):
    app.dependency_overrides[get_voice_explanation_service] = lambda: mock_voice_service
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_voice_endpoint_returns_cached_asset(client_with_voice_mock, mock_voice_service):
    mock_voice_service.generate_voice.return_value = VoiceExplanationResponse(
        id=uuid.uuid4(),
        created_at=datetime.now(UTC),
        project_id=PROJECT_ID,
        explanation_id=EXPLANATION_ID,
        voice_provider="elevenlabs",
        voice_model="default",
        language="en",
        script_text="Hey there! I'm your project mentor.",
        audio_url="http://localhost:8000/api/v1/media/audio/test.mp3",
        duration_seconds=45.0,
        from_cache=True,
    )

    response = client_with_voice_mock.post(
        f"/api/v1/projects/{PROJECT_ID}/explanations/{EXPLANATION_ID}/voice",
        json={
            "voice_provider": "elevenlabs",
            "voice_model": "default",
            "language": "en",
            "voice_style": "mentor",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["from_cache"] is True
    assert body["data"]["audio_url"].endswith(".mp3")
    mock_voice_service.generate_voice.assert_called_once()


def test_build_voice_script_truncates_long_text():
    explanation = ProjectExplanation(
        id=EXPLANATION_ID,
        project_id=PROJECT_ID,
        section_type=ExplanationSectionType.OVERVIEW,
        title="Project Overview",
        simple_explanation=" ".join(["word"] * 800),
        display_order=1,
    )

    script = build_voice_script(explanation, voice_style="mentor", max_words=350)
    assert len(script.split()) <= 360
    assert "project mentor" in script.lower()


def test_estimate_duration_seconds():
    assert estimate_duration_seconds(150) == 60.0


def test_generate_voice_calls_tts_when_not_cached(monkeypatch):
    monkeypatch.setattr("app.services.voice_explanation_service.settings.voice_mock_mode", True)

    db = MagicMock()
    projects = MagicMock()
    explanations = MagicMock()
    audio_assets = MagicMock()
    tts_client = MagicMock()
    audio_storage = MagicMock()

    projects.get_by_id.return_value = MagicMock()
    explanation = ProjectExplanation(
        id=EXPLANATION_ID,
        project_id=PROJECT_ID,
        section_type=ExplanationSectionType.OVERVIEW,
        title="Overview",
        simple_explanation="This project helps students learn software architecture.",
        display_order=1,
    )
    explanations.get_by_id.return_value = explanation
    audio_assets.find_cached.return_value = None
    tts_client.synthesize.return_value = b"\xff\xfb\x90\x00"
    audio_storage.save_audio.return_value = f"audio/{PROJECT_ID}/{EXPLANATION_ID}/file.mp3"

    def _persist_asset(asset):
        asset.created_at = datetime.now(UTC)
        return asset

    audio_assets.create.side_effect = _persist_asset

    service = VoiceExplanationService(
        db,
        tts_client=tts_client,
        audio_storage=audio_storage,
    )
    service.projects = projects
    service.explanations = explanations
    service.audio_assets = audio_assets

    request = VoiceExplanationRequest()
    result = service.generate_voice(PROJECT_ID, EXPLANATION_ID, request)

    tts_client.synthesize.assert_called_once()
    audio_assets.create.assert_called_once()
    db.commit.assert_called_once()
    assert result.from_cache is False
    assert result.audio_url.endswith(".mp3")
