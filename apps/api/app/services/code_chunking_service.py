"""Code chunking orchestration — chunk, persist, and serve."""

from __future__ import annotations

import uuid
from pathlib import Path

from sqlalchemy.orm import Session

from app.analyzers.chunking.engine import FileChunkingEngine
from app.analyzers.chunking.types import FileChunkInput
from app.core.config import settings
from app.core.exceptions import ProjectNotFoundError
from app.core.logging import get_logger
from app.models.project_question import ProjectCodeChunk
from app.repositories.project_child_repository import (
    ProjectCodeChunkRepository,
    ProjectFileRepository,
    ProjectUploadRepository,
)
from app.repositories.project_repository import ProjectRepository
from app.schemas.chunks import CodeChunksResponse, CodeChunksSummarySchema
from app.schemas.project_entities import ProjectCodeChunkRead
from app.parsers.secret_redaction import redact_secrets
from app.storage import get_storage

logger = get_logger(__name__)


class CodeChunkingService:
    """Prepares code chunks for RAG and persists them to project_code_chunks."""

    def __init__(
        self,
        db: Session,
        *,
        engine: FileChunkingEngine | None = None,
    ) -> None:
        self.db = db
        self.engine = engine or FileChunkingEngine(
            max_chunk_chars=settings.max_chunk_chars,
            min_chunk_chars=settings.min_chunk_chars,
            overlap_lines=settings.overlap_lines,
            max_file_size_for_chunking=settings.max_file_size_for_chunking,
        )
        self.projects = ProjectRepository(db)
        self.files = ProjectFileRepository(db)
        self.uploads = ProjectUploadRepository(db)
        self.chunks = ProjectCodeChunkRepository(db)
        self.storage = get_storage()

    def get_chunks(
        self,
        project_id: uuid.UUID,
        *,
        refresh: bool = False,
    ) -> CodeChunksResponse:
        project = self.projects.get_by_id(project_id)
        if project is None:
            raise ProjectNotFoundError(str(project_id))

        if not refresh:
            existing = self.chunks.list_all_by_project(project_id)
            if existing:
                return self._build_response(project_id, existing, from_cache=True)

        persisted = self.chunk_and_persist(project_id)
        return self._build_response(project_id, persisted, from_cache=False)

    def chunk_and_persist(self, project_id: uuid.UUID) -> list[ProjectCodeChunk]:
        project = self.projects.get_by_id(project_id)
        if project is None:
            raise ProjectNotFoundError(str(project_id))

        records = self.files.list_all_by_project(project_id)
        root = self._latest_extraction_root(project_id)
        sources: list[FileChunkInput] = []

        for record in records:
            content = self._read_file_content(root, record.path)
            if content is None:
                continue
            sources.append(
                FileChunkInput(
                    file_path=record.path.replace("\\", "/"),
                    language=record.language,
                    extension=record.extension,
                    file_role=record.file_role.value if record.file_role else None,
                    content=content,
                ),
            )

        file_results = self.engine.chunk_files(sources)
        path_to_file_id = {record.path.replace("\\", "/"): record.id for record in records}

        chunk_rows: list[ProjectCodeChunk] = []
        chunkable_files = 0
        skipped_files = 0

        for file_result in file_results:
            if file_result.skipped:
                skipped_files += 1
                continue
            if not file_result.chunks:
                skipped_files += 1
                continue

            file_id = path_to_file_id.get(file_result.file_path)
            if file_id is None:
                continue

            chunkable_files += 1
            for draft in file_result.chunks:
                chunk_rows.append(
                    ProjectCodeChunk(
                        project_id=project_id,
                        file_id=file_id,
                        chunk_index=draft.chunk_index,
                        chunk_text=draft.chunk_text,
                        start_line=draft.start_line,
                        end_line=draft.end_line,
                        chunk_metadata=draft.metadata,
                    ),
                )

        self.chunks.replace_for_project(project_id, chunk_rows)
        self.db.commit()

        logger.info(
            "code_chunks_persisted",
            project_id=str(project_id),
            total_chunks=len(chunk_rows),
            chunkable_files=chunkable_files,
            skipped_files=skipped_files,
        )
        return chunk_rows

    def _read_file_content(self, root: Path | None, relative_path: str) -> str | None:
        if root is None:
            return None
        file_path = root / Path(*relative_path.replace("\\", "/").split("/"))
        if not file_path.is_file():
            return None
        try:
            raw = file_path.read_text(encoding="utf-8", errors="ignore")
            redacted, _ = redact_secrets(raw)
            return redacted
        except OSError:
            return None

    def _latest_extraction_root(self, project_id: uuid.UUID) -> Path | None:
        uploads = self.uploads.list_by_project(project_id)
        if not uploads:
            return None
        latest = max(uploads, key=lambda item: item.created_at)
        root = self.storage.extraction_dir(project_id, latest.id)
        return root if root.is_dir() else None

    def _build_response(
        self,
        project_id: uuid.UUID,
        rows: list[ProjectCodeChunk],
        *,
        from_cache: bool,
    ) -> CodeChunksResponse:
        file_ids = {row.file_id for row in rows}
        total_files = len(self.files.list_all_by_project(project_id))
        return CodeChunksResponse(
            project_id=str(project_id),
            chunks=[ProjectCodeChunkRead.model_validate(row) for row in rows],
            summary=CodeChunksSummarySchema(
                total_files=total_files,
                chunkable_files=len(file_ids),
                skipped_files=max(0, total_files - len(file_ids)),
                total_chunks=len(rows),
            ),
            from_cache=from_cache,
        )
