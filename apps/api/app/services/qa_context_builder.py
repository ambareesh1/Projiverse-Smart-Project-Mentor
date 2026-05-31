"""Assemble grounded Q&A context from persisted project analysis."""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.ai.qa_parser import QAContextSnapshot, match_files_in_question
from app.analyzers.qa.keyword_search import SearchHit
from app.analyzers.qa.retrieval import ContextRetriever, KeywordContextRetriever
from app.core.exceptions import ProjectNotFoundError
from app.repositories.project_child_repository import (
    ProjectApiEndpointRepository,
    ProjectCodeChunkRepository,
    ProjectDatabaseEntityRepository,
    ProjectExplanationRepository,
    ProjectFileRepository,
    ProjectGlossaryTermRepository,
    ProjectModuleRepository,
)
from app.repositories.project_repository import ProjectRepository


@dataclass
class QAContextBundle:
    project_title: str
    project_description: str | None
    context_notes: str
    explanations_context: str
    files_context: str
    modules_context: str
    api_endpoints_context: str
    database_entities_context: str
    glossary_context: str
    retrieved_chunks: str
    snapshot: QAContextSnapshot


class QAContextBuilder:
    """Builds retrieval-augmented context for project Q&A."""

    def __init__(
        self,
        db: Session,
        *,
        retriever: ContextRetriever | None = None,
    ) -> None:
        self.db = db
        self.projects = ProjectRepository(db)
        self.explanations = ProjectExplanationRepository(db)
        self.files = ProjectFileRepository(db)
        self.modules = ProjectModuleRepository(db)
        self.api_endpoints = ProjectApiEndpointRepository(db)
        self.db_entities = ProjectDatabaseEntityRepository(db)
        self.glossary = ProjectGlossaryTermRepository(db)
        self.chunks = ProjectCodeChunkRepository(db)
        self.retriever = retriever or KeywordContextRetriever(db)

    def build(self, project_id: uuid.UUID, question: str) -> QAContextBundle:
        project = self.projects.get_by_id(project_id)
        if project is None:
            raise ProjectNotFoundError(str(project_id))

        hits = self.retriever.retrieve(project_id, question)
        file_rows = self.files.list_all_by_project(project_id)
        file_paths = [row.path for row in file_rows]
        matched_paths = match_files_in_question(question, file_paths)

        chunk_hits = [hit for hit in hits if hit.source == "code_chunk"]
        if matched_paths:
            chunk_hits = self._boost_file_hits(chunk_hits, matched_paths, project_id)

        explanation_rows = self.explanations.list_all_by_project(project_id)
        module_rows = self.modules.list_all_by_project(project_id)
        endpoint_rows = self.api_endpoints.list_all_by_project(project_id)
        entity_rows = self.db_entities.list_all_by_project(project_id)
        glossary_rows = self.glossary.list_all_by_project(project_id)
        chunk_count = self.chunks.count_by_project(project_id)

        snapshot = QAContextSnapshot(
            project_title=project.title,
            hits=hits,
            has_explanations=bool(explanation_rows),
            has_files=bool(file_rows),
            has_modules=bool(module_rows),
            has_api_endpoints=bool(endpoint_rows),
            has_db_entities=bool(entity_rows),
            has_glossary=bool(glossary_rows),
            has_chunks=chunk_count > 0,
            matched_file_paths=matched_paths,
        )

        chunk_sources = chunk_hits or [hit for hit in hits if hit.source == "code_chunk"]
        return QAContextBundle(
            project_title=project.title,
            project_description=project.description,
            context_notes=self._format_context_notes(snapshot),
            explanations_context=self._format_explanation_hits(hits, explanation_rows),
            files_context=self._format_files(file_rows, matched_paths),
            modules_context=self._format_modules(module_rows, hits),
            api_endpoints_context=self._format_endpoints(endpoint_rows, hits),
            database_entities_context=self._format_entities(entity_rows, hits),
            glossary_context=self._format_glossary(glossary_rows, hits),
            retrieved_chunks=self._format_chunk_hits(chunk_sources),
            snapshot=snapshot,
        )

    def _boost_file_hits(
        self,
        chunk_hits: list[SearchHit],
        matched_paths: list[str],
        project_id: uuid.UUID,
    ) -> list[SearchHit]:
        boosted = list(chunk_hits)
        existing_paths = {hit.file_path for hit in boosted if hit.file_path}
        file_map = {row.path: row for row in self.files.list_all_by_project(project_id)}

        for path in matched_paths:
            if path in existing_paths:
                continue
            file_row = file_map.get(path)
            if file_row is None:
                continue
            for chunk in self.chunks.list_all_by_project(project_id):
                if chunk.file_id != file_row.id:
                    continue
                boosted.append(
                    SearchHit(
                        source="code_chunk",
                        score=1.0,
                        text=chunk.chunk_text[:2000],
                        file_path=path,
                        title=path,
                        metadata={"start_line": chunk.start_line, "end_line": chunk.end_line},
                    )
                )
                break
        boosted.sort(key=lambda hit: hit.score, reverse=True)
        return boosted[:12]

    def _format_context_notes(self, snapshot: QAContextSnapshot) -> str:
        from app.ai.qa_parser import _context_notes

        return _context_notes(snapshot)

    def _format_explanation_hits(self, hits, explanation_rows) -> str:
        matched = [hit for hit in hits if hit.source == "explanation"]
        if matched:
            return "\n\n".join(
                f"[{hit.metadata.get('section_type', 'section')}] {hit.title}\n{hit.text[:1200]}"
                for hit in matched
            )
        if not explanation_rows:
            return "No stored explanations yet."
        overview = explanation_rows[0]
        return f"[overview fallback] {overview.title}\n{overview.simple_explanation[:1200]}"

    def _format_files(self, file_rows, matched_paths: list[str]) -> str:
        if not file_rows:
            return "No indexed project files."
        lines: list[str] = []
        for row in file_rows[:40]:
            prefix = "* " if row.path in matched_paths else "- "
            role = row.file_role.value if row.file_role else "unknown"
            lines.append(
                f"{prefix}{row.path} (role: {role}, lang: {row.language or 'unknown'})"
            )
        if matched_paths:
            lines.insert(0, f"Question references these files: {', '.join(matched_paths)}")
        return "\n".join(lines)

    def _format_modules(self, module_rows, hits) -> str:
        matched = {hit.title for hit in hits if hit.source == "module"}
        if not module_rows:
            return "No modules detected."
        lines = []
        for row in module_rows:
            marker = "* " if row.name in matched else "- "
            description = row.description or "No description"
            lines.append(f"{marker}{row.name} ({row.module_type.value}): {description}")
        return "\n".join(lines)

    def _format_endpoints(self, endpoint_rows, hits) -> str:
        if not endpoint_rows:
            return "No API endpoints detected."
        matched_text = {hit.text for hit in hits if hit.source == "api_endpoint"}
        lines = []
        for row in endpoint_rows[:30]:
            text = (
                f"{row.method} {row.path} (handler: {row.handler_name or 'unknown'}, "
                f"file: {row.controller_file or 'unknown'})"
            )
            marker = "* " if text in matched_text else "- "
            lines.append(marker + text)
        return "\n".join(lines)

    def _format_entities(self, entity_rows, hits) -> str:
        if not entity_rows:
            return "No database entities detected."
        matched_text = {hit.text for hit in hits if hit.source == "database_entity"}
        lines = []
        for row in entity_rows[:30]:
            text = (
                f"{row.entity_name} ({row.entity_type.value}, "
                f"file: {row.source_file or 'unknown'})"
            )
            marker = "* " if text in matched_text else "- "
            lines.append(marker + text)
        return "\n".join(lines)

    def _format_glossary(self, glossary_rows, hits) -> str:
        matched_terms = {hit.title for hit in hits if hit.source == "glossary"}
        if not glossary_rows:
            return "No glossary terms generated yet."
        lines = []
        for row in glossary_rows[:25]:
            marker = "* " if row.term in matched_terms else "- "
            lines.append(f"{marker}{row.term}: {row.simple_meaning[:300]}")
        return "\n".join(lines)

    def _format_chunk_hits(self, chunk_hits: list[SearchHit]) -> str:
        if not chunk_hits:
            return "No matching code chunks found."
        blocks = []
        for hit in chunk_hits[:8]:
            path = hit.file_path or "unknown"
            blocks.append(f"--- {path} ---\n{hit.text[:1500]}")
        return "\n\n".join(blocks)
