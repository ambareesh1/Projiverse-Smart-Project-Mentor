"""Project Q&A request and response schemas."""

from __future__ import annotations

from uuid import UUID

from pydantic import Field

from app.models.enums import AnswerLevel
from app.schemas.common import SchemaBase


class AskQuestionRequest(SchemaBase):
    question: str = Field(min_length=3, max_length=2000)
    answer_level: AnswerLevel = AnswerLevel.BEGINNER
    include_code_references: bool = True


class RelatedFileRef(SchemaBase):
    path: str
    role: str | None = None
    language: str | None = None
    relevance: str | None = None


class AskQuestionResponse(SchemaBase):
    question_id: UUID
    answer: str
    simple_summary: str
    related_files: list[RelatedFileRef]
    related_terms: list[str]
    suggested_followup_questions: list[str]
    viva_tip: str | None = None
    industry_note: str | None = None
    answer_level: AnswerLevel
    context_notes: str | None = None


class SuggestedQuestionsResponse(SchemaBase):
    project_id: UUID
    questions: list[str]
