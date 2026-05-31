"""Project glossary endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Query

from app.api.deps import GlossaryGeneratorServiceDep
from app.core.responses import ApiResponse, success_response
from app.schemas.glossary import GlossaryResponse, HighlightTermsResponse

router = APIRouter(
    prefix="/projects",
    tags=["glossary"],
    responses={404: {"description": "Project or section not found"}},
)


@router.get(
    "/{project_id}/glossary",
    response_model=ApiResponse[GlossaryResponse],
    summary="Get project glossary terms",
    description=(
        "Returns project-specific glossary terms with meanings and learning resource links. "
        "Use refresh=true to regenerate from analysis data and explanations."
    ),
)
def get_project_glossary(
    project_id: uuid.UUID,
    service: GlossaryGeneratorServiceDep,
    refresh: bool = Query(False, description="Regenerate glossary from project analysis"),
) -> ApiResponse[GlossaryResponse]:
    result = service.get_glossary(project_id, refresh=refresh)
    return success_response(result, message="Glossary retrieved successfully")


@router.get(
    "/{project_id}/highlight-terms",
    response_model=ApiResponse[HighlightTermsResponse],
    summary="Get highlightable glossary terms for an explanation section",
    description=(
        "Returns explanation text with matched glossary term metadata for frontend "
        "highlighting. Only meaningful technical terms are matched."
    ),
)
def get_highlight_terms(
    project_id: uuid.UUID,
    service: GlossaryGeneratorServiceDep,
    section_id: uuid.UUID = Query(..., description="Explanation section UUID"),
) -> ApiResponse[HighlightTermsResponse]:
    result = service.get_highlight_terms(project_id, section_id)
    return success_response(result, message="Highlight terms retrieved successfully")
