"""Split source files into RAG-ready chunks at logical boundaries."""

from __future__ import annotations

from app.analyzers.chunking.types import ChunkDraft, FileChunkInput, FileChunkResult
from app.analyzers.code_intelligence.csharp_parser import CSharpParser
from app.analyzers.code_intelligence.java_parser import JavaParser
from app.analyzers.code_intelligence.javascript_parser import JavaScriptParser
from app.analyzers.code_intelligence.python_parser import PythonParser
from app.analyzers.code_intelligence.sql_parser import SqlParser
from app.analyzers.code_intelligence.types import DetectedSymbol, FileIntelligence
from app.models.enums import FileRole, ModuleType

_BOUNDARY_KINDS = frozenset(
    {
        "function",
        "class",
        "component",
        "controller",
        "service",
        "repository",
        "model",
        "middleware",
        "route_handler",
    },
)

_ROLE_TO_MODULE: dict[str, ModuleType] = {
    FileRole.FRONTEND: ModuleType.FRONTEND,
    FileRole.BACKEND: ModuleType.BACKEND,
    FileRole.DATABASE: ModuleType.DATABASE,
    FileRole.AI: ModuleType.AI,
    FileRole.DEVOPS: ModuleType.DEVOPS,
    FileRole.CONFIG: ModuleType.SHARED,
    FileRole.TEST: ModuleType.SHARED,
    FileRole.DOCS: ModuleType.SHARED,
    FileRole.UNKNOWN: ModuleType.UNKNOWN,
}

_PARSERS = [
    PythonParser(),
    JavaScriptParser(),
    CSharpParser(),
    JavaParser(),
    SqlParser(),
]


class BoundarySplitter:
    """Chunk files by symbol boundaries with line-range fallback."""

    def __init__(
        self,
        *,
        max_chunk_chars: int,
        min_chunk_chars: int,
        overlap_lines: int,
    ) -> None:
        self.max_chunk_chars = max_chunk_chars
        self.min_chunk_chars = min_chunk_chars
        self.overlap_lines = overlap_lines

    def chunk_file(self, source: FileChunkInput) -> FileChunkResult:
        lines = source.content.splitlines()
        if not lines:
            return FileChunkResult(
                file_path=source.file_path,
                chunks=[],
                skipped=True,
                skip_reason="empty",
            )

        module_type = self._resolve_module_type(source)
        intelligence = self._analyze(source)
        boundaries = self._collect_boundaries(intelligence, len(lines))
        segments = self._segments_from_boundaries(boundaries, len(lines))

        raw_chunks: list[ChunkDraft] = []
        for start, end, symbols in segments:
            segment_text = "\n".join(lines[start - 1 : end])
            if len(segment_text) <= self.max_chunk_chars:
                raw_chunks.append(
                    self._make_chunk(
                        segment_text,
                        start,
                        end,
                        source,
                        module_type,
                        symbols,
                    ),
                )
            else:
                raw_chunks.extend(
                    self._split_by_lines(
                        lines,
                        start,
                        end,
                        source,
                        module_type,
                        symbols,
                    ),
                )

        if not raw_chunks:
            raw_chunks = self._split_by_lines(
                lines,
                1,
                len(lines),
                source,
                module_type,
                [],
            )

        merged = self._merge_tiny_chunks(raw_chunks)
        indexed = [
            ChunkDraft(
                chunk_index=index,
                chunk_text=chunk.chunk_text,
                start_line=chunk.start_line,
                end_line=chunk.end_line,
                metadata=chunk.metadata,
            )
            for index, chunk in enumerate(merged)
        ]
        return FileChunkResult(file_path=source.file_path, chunks=indexed)

    def _analyze(self, source: FileChunkInput) -> FileIntelligence:
        parser = self._select_parser(source.language, source.extension)
        if parser is None:
            return FileIntelligence(file_path=source.file_path, language=source.language)
        return parser.parse(source.file_path, source.content)

    def _select_parser(self, language: str | None, extension: str | None):
        for parser in _PARSERS:
            if parser.supports(language=language, extension=extension):
                return parser
        return None

    def _collect_boundaries(
        self,
        intelligence: FileIntelligence,
        total_lines: int,
    ) -> list[tuple[int, list[DetectedSymbol]]]:
        by_line: dict[int, list[DetectedSymbol]] = {}

        for symbol in intelligence.detected_symbols:
            if symbol.line is None or symbol.kind not in _BOUNDARY_KINDS:
                continue
            by_line.setdefault(symbol.line, []).append(symbol)

        for route in intelligence.api_routes:
            handler = route.handler_name
            handler_symbol = next(
                (
                    symbol
                    for symbol in intelligence.detected_symbols
                    if symbol.name == handler and symbol.line is not None
                ),
                None,
            )
            if handler_symbol is not None:
                by_line.setdefault(handler_symbol.line, []).append(
                    DetectedSymbol(
                        name=handler_symbol.name,
                        kind="route_handler",
                        line=handler_symbol.line,
                        confidence_score=route.confidence_score,
                    ),
                )

        for entity in intelligence.db_entities:
            entity_symbol = next(
                (
                    symbol
                    for symbol in intelligence.detected_symbols
                    if symbol.name == entity.name and symbol.line is not None
                ),
                None,
            )
            if entity_symbol is not None and entity_symbol.kind not in _BOUNDARY_KINDS:
                by_line.setdefault(entity_symbol.line, []).append(
                    DetectedSymbol(
                        name=entity_symbol.name,
                        kind="model",
                        line=entity_symbol.line,
                        confidence_score=entity.confidence_score,
                    ),
                )

        if not by_line:
            return [(1, [])]

        sorted_lines = sorted(by_line)
        boundaries: list[tuple[int, list[DetectedSymbol]]] = []
        for line in sorted_lines:
            if 1 <= line <= total_lines:
                boundaries.append((line, by_line[line]))
        return boundaries

    def _segments_from_boundaries(
        self,
        boundaries: list[tuple[int, list[DetectedSymbol]]],
        total_lines: int,
    ) -> list[tuple[int, int, list[DetectedSymbol]]]:
        if boundaries == [(1, [])]:
            return [(1, total_lines, [])]

        segments: list[tuple[int, int, list[DetectedSymbol]]] = []
        for index, (start_line, symbols) in enumerate(boundaries):
            end_line = (
                boundaries[index + 1][0] - 1
                if index + 1 < len(boundaries)
                else total_lines
            )
            if end_line >= start_line:
                segments.append((start_line, end_line, symbols))
        return segments

    def _split_by_lines(
        self,
        lines: list[str],
        start_line: int,
        end_line: int,
        source: FileChunkInput,
        module_type: ModuleType,
        symbols: list[DetectedSymbol],
    ) -> list[ChunkDraft]:
        segment_lines = lines[start_line - 1 : end_line]
        if not segment_lines:
            return []

        chunks: list[ChunkDraft] = []
        cursor = 0
        while cursor < len(segment_lines):
            block_end = cursor + 1
            while block_end <= len(segment_lines):
                candidate = "\n".join(segment_lines[cursor:block_end])
                if len(candidate) > self.max_chunk_chars and block_end > cursor + 1:
                    block_end -= 1
                    break
                if block_end == len(segment_lines):
                    break
                block_end += 1

            block_text = "\n".join(segment_lines[cursor:block_end])
            abs_start = start_line + cursor
            abs_end = start_line + block_end - 1
            chunks.append(
                self._make_chunk(block_text, abs_start, abs_end, source, module_type, symbols),
            )

            if block_end >= len(segment_lines):
                break
            cursor = max(block_end - self.overlap_lines, cursor + 1)

        return chunks

    def _merge_tiny_chunks(self, chunks: list[ChunkDraft]) -> list[ChunkDraft]:
        if not chunks:
            return []

        merged: list[ChunkDraft] = []
        buffer: ChunkDraft | None = None

        for chunk in chunks:
            if buffer is None:
                buffer = chunk
                continue

            if (
                len(buffer.chunk_text) < self.min_chunk_chars
                or len(chunk.chunk_text) < self.min_chunk_chars
            ):
                buffer = self._combine_chunks(buffer, chunk)
            else:
                merged.append(buffer)
                buffer = chunk

        if buffer is not None:
            if merged and len(buffer.chunk_text) < self.min_chunk_chars:
                merged[-1] = self._combine_chunks(merged[-1], buffer)
            else:
                merged.append(buffer)

        min_len = self.min_chunk_chars // 2
        return [chunk for chunk in merged if len(chunk.chunk_text.strip()) >= min_len]

    def _combine_chunks(self, first: ChunkDraft, second: ChunkDraft) -> ChunkDraft:
        symbols = list(
            dict.fromkeys(
                (first.metadata.get("symbols") or []) + (second.metadata.get("symbols") or []),
            ),
        )
        return ChunkDraft(
            chunk_index=first.chunk_index,
            chunk_text=f"{first.chunk_text}\n{second.chunk_text}",
            start_line=first.start_line,
            end_line=second.end_line,
            metadata={**first.metadata, "symbols": symbols},
        )

    def _make_chunk(
        self,
        text: str,
        start_line: int,
        end_line: int,
        source: FileChunkInput,
        module_type: ModuleType,
        symbols: list[DetectedSymbol],
    ) -> ChunkDraft:
        symbol_names = [symbol.name for symbol in symbols]
        return ChunkDraft(
            chunk_index=0,
            chunk_text=text,
            start_line=start_line,
            end_line=end_line,
            metadata={
                "language": source.language,
                "file_path": source.file_path,
                "file_role": source.file_role,
                "symbols": symbol_names,
                "module_type": module_type.value,
            },
        )

    def _resolve_module_type(self, source: FileChunkInput) -> ModuleType:
        if source.file_role:
            return _ROLE_TO_MODULE.get(source.file_role, ModuleType.UNKNOWN)

        path = source.file_path.lower()
        if "frontend" in path or "components" in path or "pages" in path:
            return ModuleType.FRONTEND
        if "test" in path:
            return ModuleType.SHARED
        if source.extension in {"sql"}:
            return ModuleType.DATABASE
        return ModuleType.UNKNOWN
