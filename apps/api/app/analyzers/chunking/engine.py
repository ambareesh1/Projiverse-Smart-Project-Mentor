"""Prepare code chunks for RAG embedding — no persistence or API calls."""

from __future__ import annotations

from app.analyzers.chunking.boundary_splitter import BoundarySplitter
from app.analyzers.chunking.types import ChunkDraft, FileChunkInput, FileChunkResult
from app.core.logging import get_logger
from app.parsers.file_rules import is_binary_extension, path_has_ignored_dir

logger = get_logger(__name__)

_TEXT_SAMPLE_BYTES = 8192


class FileChunkingEngine:
    """
    Splits safe text source files into RAG-ready chunks.

    Uses logical boundaries (functions, classes, components, routes, models)
    with line-range fallback. Does not call embedding APIs.
    """

    def __init__(
        self,
        *,
        max_chunk_chars: int = 4000,
        min_chunk_chars: int = 80,
        overlap_lines: int = 3,
        max_file_size_for_chunking: int = 5 * 1024 * 1024,
    ) -> None:
        self.max_file_size_for_chunking = max_file_size_for_chunking
        self._splitter = BoundarySplitter(
            max_chunk_chars=max_chunk_chars,
            min_chunk_chars=min_chunk_chars,
            overlap_lines=overlap_lines,
        )

    def chunk_files(self, files: list[FileChunkInput]) -> list[FileChunkResult]:
        results: list[FileChunkResult] = []
        total_chunks = 0

        for source in files:
            skip_reason = self._skip_reason(source)
            if skip_reason:
                results.append(
                    FileChunkResult(
                        file_path=source.file_path,
                        chunks=[],
                        skipped=True,
                        skip_reason=skip_reason,
                    ),
                )
                continue

            file_result = self._splitter.chunk_file(source)
            total_chunks += len(file_result.chunks)
            results.append(file_result)

        logger.info(
            "code_chunks_prepared",
            files=len(files),
            chunkable=sum(1 for item in results if not item.skipped),
            chunks=total_chunks,
        )
        return results

    def chunk_file(self, source: FileChunkInput) -> list[ChunkDraft]:
        skip_reason = self._skip_reason(source)
        if skip_reason:
            return []
        return self._splitter.chunk_file(source).chunks

    def _skip_reason(self, source: FileChunkInput) -> str | None:
        if not source.content or not source.content.strip():
            return "empty"

        if path_has_ignored_dir(source.file_path):
            return "ignored_path"

        if is_binary_extension(source.file_path):
            return "binary_extension"

        encoded_size = len(source.content.encode("utf-8"))
        if encoded_size > self.max_file_size_for_chunking:
            return "file_too_large"

        sample = source.content[:_TEXT_SAMPLE_BYTES]
        if "\0" in sample:
            return "binary_content"

        return None
