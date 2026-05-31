"""Project Q&A endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter

from app.api.deps import ProjectQAServiceDep
from app.core.responses import ApiResponse, success_response
from app.schemas.qa import AskQuestionRequest, AskQuestionResponse, SuggestedQuestionsResponse

router = APIRouter(
    prefix="/projects",
    tags=["qa"],
    responses={404: {"description": "Project not found"}},
)


@router.post(
    "/{project_id}/ask",
    response_model=ApiResponse[AskQuestionResponse],
    summary="Ask a question about the project",
    description=(
        "Answers student questions using stored explanations, file metadata, modules, "
        "API endpoints, database entities, code chunks, and glossary terms."
    ),
)
def ask_project_question(
    project_id: uuid.UUID,
    body: AskQuestionRequest,
    service: ProjectQAServiceDep,
) -> ApiResponse[AskQuestionResponse]:
    result = service.ask_question(project_id, body)
    return success_response(result, message="Question answered successfully")


@router.get(
    "/{project_id}/suggested-questions",
    response_model=ApiResponse[SuggestedQuestionsResponse],
    summary="Get suggested questions for a project",
    description="Returns starter questions students can ask about the uploaded project.",
)
def get_suggested_questions(
    project_id: uuid.UUID,
    service: ProjectQAServiceDep,
) -> ApiResponse[SuggestedQuestionsResponse]:
    result = service.get_suggested_questions(project_id)
    return success_response(result, message="Suggested questions retrieved successfully")
