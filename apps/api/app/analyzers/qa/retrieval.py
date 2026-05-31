"""Retrieval interface — keyword search today, vector search ready for pgvector/Qdrant."""

from __future__ import annotations

import uuid
from typing import Protocol

from sqlalchemy.orm import Session

from app.analyzers.qa.keyword_search import KeywordSearchEngine, SearchHit
from app.core.logging import get_logger
from app.parsers.secret_redaction import redact_secrets
from app.repositories.project_child_repository import (
    ProjectApiEndpointRepository,
    ProjectCodeChunkRepository,
    ProjectDatabaseEntityRepository,
    ProjectExplanationRepository,
    ProjectFileRepository,
    ProjectGlossaryTermRepository,
    ProjectModuleRepository,
)

logger = get_logger(__name__)


class ContextRetriever(Protocol):
    """Pluggable retrieval backend for project Q&A."""

    def retrieve(self, project_id: uuid.UUID, question: str) -> list[SearchHit]:
        ...


class KeywordContextRetriever:
    """Keyword overlap retrieval over persisted project analysis data."""

    def __init__(self, db: Session, *, engine: KeywordSearchEngine | None = None) -> None:
        self.db = db
        self.engine = engine or KeywordSearchEngine()
        self.explanations = ProjectExplanationRepository(db)
        self.chunks = ProjectCodeChunkRepository(db)
        self.files = ProjectFileRepository(db)
        self.modules = ProjectModuleRepository(db)
        self.api_endpoints = ProjectApiEndpointRepository(db)
        self.db_entities = ProjectDatabaseEntityRepository(db)
        self.glossary = ProjectGlossaryTermRepository(db)

    def retrieve(self, project_id: uuid.UUID, question: str) -> list[SearchHit]:
        file_paths = {row.id: row.path for row in self.files.list_all_by_project(project_id)}

        explanation_rows = self.explanations.list_all_by_project(project_id)
        explanation_inputs = [
            (row.section_type.value, row.title, row.simple_explanation)
            for row in explanation_rows
        ]

        chunk_inputs: list[tuple[str, str, int | None, int | None]] = []
        for chunk in self.chunks.list_all_by_project(project_id):
            path = file_paths.get(chunk.file_id, "unknown")
            safe_text, _ = redact_secrets(chunk.chunk_text)
            chunk_inputs.append((path, safe_text, chunk.start_line, chunk.end_line))

        module_inputs = [
            (row.name, row.description or "")
            for row in self.modules.list_all_by_project(project_id)
        ]

        endpoint_inputs = [
            f"{row.method} {row.path} (handler: {row.handler_name or 'unknown'}, "
            f"file: {row.controller_file or 'unknown'})"
            for row in self.api_endpoints.list_all_by_project(project_id)
        ]

        entity_inputs = [
            f"{row.entity_name} ({row.entity_type.value}, file: {row.source_file or 'unknown'})"
            for row in self.db_entities.list_all_by_project(project_id)
        ]

        glossary_inputs = [
            (row.term, row.simple_meaning)
            for row in self.glossary.list_all_by_project(project_id)
        ]

        return self.engine.search(
            question,
            explanations=explanation_inputs,
            chunks=chunk_inputs,
            modules=module_inputs,
            api_endpoints=endpoint_inputs,
            db_entities=entity_inputs,
            glossary_terms=glossary_inputs,
        )


class VectorContextRetriever:
    """
    Vector similarity retrieval placeholder for pgvector or Qdrant.

    Wire this implementation when embeddings are available on ``project_code_chunks``.
    """

    backend: str = "none"

    def __init__(self, db: Session, *, backend: str = "pgvector") -> None:
        self.db = db
        self.backend = backend

    def retrieve(self, project_id: uuid.UUID, question: str) -> list[SearchHit]:
        logger.info(
            "vector_retrieval_not_configured",
            project_id=str(project_id),
            backend=self.backend,
        )
        return []
