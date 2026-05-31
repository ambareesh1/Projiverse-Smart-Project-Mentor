"""On-demand voice explanation endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, status

from app.api.deps import VoiceExplanationServiceDep
from app.core.responses import ApiResponse, success_response
from app.schemas.voice import VoiceExplanationRequest, VoiceExplanationResponse

router = APIRouter(
    prefix="/projects",
    tags=["voice"],
    responses={
        404: {"description": "Project or explanation not found"},
        502: {"description": "Voice provider error"},
        503: {"description": "Voice not configured"},
    },
)


@router.post(
    "/{project_id}/explanations/{explanation_id}/voice",
    response_model=ApiResponse[VoiceExplanationResponse],
    status_code=status.HTTP_200_OK,
    summary="Generate or fetch cached voice explanation",
    description=(
        "Generates mentor-style audio on demand via ElevenLabs. "
        "Returns cached audio when the same explanation, language, and model were "
        "already synthesized."
    ),
)
def generate_voice_explanation(
    project_id: uuid.UUID,
    explanation_id: uuid.UUID,
    body: VoiceExplanationRequest,
    service: VoiceExplanationServiceDep,
) -> ApiResponse[VoiceExplanationResponse]:
    result = service.generate_voice(project_id, explanation_id, body)
    message = (
        "Voice explanation retrieved from cache"
        if result.from_cache
        else "Voice explanation generated successfully"
    )
    return success_response(result, message=message)
