"""Project Q&A agent — grounded answers from stored analysis data."""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.ai.llm_gateway import LLMGateway, ModelType
from app.ai.prompts.qa_prompt import build_qa_prompt
from app.ai.qa_parser import parse_qa_response
from app.analyzers.qa.retrieval import ContextRetriever, KeywordContextRetriever
from app.analyzers.qa.suggested_questions import (
    CONDITIONAL_QUESTIONS,
    DEFAULT_SUGGESTED_QUESTIONS,
)
from app.core.exceptions import ProjectNotFoundError
from app.core.logging import get_logger
from app.models.enums import AnswerLevel
from app.repositories.project_child_repository import ProjectQuestionRepository
from app.repositories.project_repository import ProjectRepository
from app.schemas.qa import AskQuestionRequest, AskQuestionResponse, SuggestedQuestionsResponse
from app.schemas.tech_stack import TechStackSummarySchema
from app.services.qa_context_builder import QAContextBuilder

logger = get_logger(__name__)


class ProjectQAService:
    """Answers student questions using keyword retrieval and LLM synthesis."""

    def __init__(
        self,
        db: Session,
        *,
        gateway: LLMGateway | None = None,
        context_builder: QAContextBuilder | None = None,
        retriever: ContextRetriever | None = None,
    ) -> None:
        self.db = db
        self.projects = ProjectRepository(db)
        self.questions = ProjectQuestionRepository(db)
        self.gateway = gateway or LLMGateway()
        retriever = retriever or KeywordContextRetriever(db)
        self.context_builder = context_builder or QAContextBuilder(db, retriever=retriever)

    def ask_question(
        self,
        project_id: uuid.UUID,
        request: AskQuestionRequest,
    ) -> AskQuestionResponse:
        project = self.projects.get_by_id(project_id)
        if project is None:
            raise ProjectNotFoundError(str(project_id))

        context_bundle = self.context_builder.build(project_id, request.question)
        prompt = build_qa_prompt(
            project_name=context_bundle.project_title,
            project_description=context_bundle.project_description or "",
            question=request.question,
            answer_level=request.answer_level,
            include_code_references=request.include_code_references,
            context_notes=context_bundle.context_notes,
            explanations_context=context_bundle.explanations_context,
            files_context=context_bundle.files_context,
            modules_context=context_bundle.modules_context,
            api_endpoints_context=context_bundle.api_endpoints_context,
            database_entities_context=context_bundle.database_entities_context,
            glossary_context=context_bundle.glossary_context,
            retrieved_chunks=context_bundle.retrieved_chunks,
        )

        logger.info(
            "qa_question_received",
            project_id=str(project_id),
            answer_level=str(request.answer_level),
            retrieval_hits=len(context_bundle.snapshot.hits),
        )

        result = self.gateway.generate_text(
            prompt,
            model_type=self._model_for_level(request.answer_level),
            temperature=0.2,
            max_tokens=2500,
        )

        question_row = self.questions.create_question(
            project_id=project_id,
            user_id=project.owner_user_id,
            question=request.question,
        )

        parsed = parse_qa_response(
            result.text,
            question=request.question,
            answer_level=request.answer_level,
            question_id=question_row.id,
            context=context_bundle.snapshot,
        )

        self.questions.save_answer(
            question_row,
            answer=parsed.answer,
            answer_json=parsed.model_dump(mode="json"),
        )
        self.db.commit()

        logger.info(
            "qa_question_answered",
            project_id=str(project_id),
            question_id=str(question_row.id),
            mock=result.mock,
        )
        return parsed

    def get_suggested_questions(self, project_id: uuid.UUID) -> SuggestedQuestionsResponse:
        project = self.projects.get_by_id(project_id)
        if project is None:
            raise ProjectNotFoundError(str(project_id))

        flags = self._project_flags(project.tech_stack_summary)
        questions = list(DEFAULT_SUGGESTED_QUESTIONS)

        for flag_name, question_text in CONDITIONAL_QUESTIONS:
            if flags.get(flag_name) and question_text not in questions:
                questions.append(question_text)

        return SuggestedQuestionsResponse(project_id=project_id, questions=questions)

    def _model_for_level(self, level: AnswerLevel | str) -> ModelType:
        level_value = level.value if isinstance(level, AnswerLevel) else str(level)
        if level_value == AnswerLevel.INDUSTRY.value:
            return ModelType.STRONG
        if level_value == AnswerLevel.VIVA.value:
            return ModelType.STANDARD
        return ModelType.CHEAP

    def _project_flags(self, raw: dict | None) -> dict[str, bool]:
        if not raw:
            return {
                "has_frontend": False,
                "has_backend": False,
                "has_database": False,
                "has_auth": False,
                "has_ai": False,
            }
        tech = TechStackSummarySchema.model_validate(raw)
        return {
            "has_frontend": bool(tech.frontend.framework or tech.frontend.libraries),
            "has_backend": bool(tech.backend.framework or tech.backend.libraries),
            "has_database": bool(tech.database.type),
            "has_auth": tech.auth.detected,
            "has_ai": tech.ai_ml.detected,
        }
