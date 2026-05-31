"""Learning roadmap endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter

from app.api.deps import LearningRoadmapServiceDep
from app.core.responses import ApiResponse, success_response
from app.schemas.learning_roadmap import LearningRoadmapRead

router = APIRouter(
    prefix="/projects",
    tags=["learning"],
    responses={404: {"description": "Project not found"}},
)


@router.get(
    "/{project_id}/learning-roadmap",
    response_model=ApiResponse[LearningRoadmapRead],
    summary="Get project learning roadmap",
    description=(
        "Returns a guided learning path tailored to the project's detected tech stack. "
        "Generated during processing and stored as a learning_roadmap explanation section."
    ),
)
def get_learning_roadmap(
    project_id: uuid.UUID,
    service: LearningRoadmapServiceDep,
) -> ApiResponse[LearningRoadmapRead]:
    roadmap = service.get_roadmap(project_id)
    return success_response(roadmap, message="Learning roadmap retrieved successfully")
