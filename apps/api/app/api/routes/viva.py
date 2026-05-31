"""Viva preparation endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter

from app.api.deps import VivaPrepServiceDep
from app.core.responses import ApiResponse, success_response
from app.schemas.viva import VivaPrepRead

router = APIRouter(
    prefix="/projects",
    tags=["viva"],
    responses={404: {"description": "Project not found"}},
)


@router.get(
    "/{project_id}/viva",
    response_model=ApiResponse[VivaPrepRead],
    summary="Get viva preparation questions",
    description=(
        "Returns categorized viva questions with short speakable answers. "
        "Stored as a viva explanation section; auto-generated if missing."
    ),
)
def get_viva_prep(
    project_id: uuid.UUID,
    service: VivaPrepServiceDep,
) -> ApiResponse[VivaPrepRead]:
    viva = service.get_viva(project_id)
    return success_response(viva, message="Viva preparation retrieved successfully")


@router.post(
    "/{project_id}/viva/generate",
    response_model=ApiResponse[VivaPrepRead],
    summary="Regenerate viva preparation",
    description="Rebuild viva questions from the latest project analysis.",
)
def generate_viva_prep(
    project_id: uuid.UUID,
    service: VivaPrepServiceDep,
) -> ApiResponse[VivaPrepRead]:
    viva = service.generate_and_persist(project_id)
    return success_response(viva, message="Viva preparation generated successfully")
