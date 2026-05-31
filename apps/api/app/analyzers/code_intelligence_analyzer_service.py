"""Static code intelligence analysis across supported languages."""

from __future__ import annotations

from dataclasses import dataclass

from app.analyzers.code_intelligence.csharp_parser import CSharpParser
from app.analyzers.code_intelligence.java_parser import JavaParser
from app.analyzers.code_intelligence.javascript_parser import JavaScriptParser
from app.analyzers.code_intelligence.python_parser import PythonParser
from app.analyzers.code_intelligence.relationship_builder import build_relationships
from app.analyzers.code_intelligence.sql_parser import SqlParser
from app.analyzers.code_intelligence.types import (
    ApiRouteDetection,
    CodeIntelligenceResult,
    DbEntityDetection,
    FileIntelligence,
)
from app.core.logging import get_logger

logger = get_logger(__name__)

_MAX_FILE_BYTES = 512_000


@dataclass
class SourceFileInput:
    path: str
    language: str | None
    extension: str | None
    content: str


class CodeIntelligenceAnalyzerService:
    """
    Parses source files with language-specific parsers (AST/regex).

    Designed for future Tree-sitter parser plugins via the parser list.
    """

    def __init__(self, parsers=None) -> None:
        self._parsers = parsers or [
            PythonParser(),
            JavaScriptParser(),
            CSharpParser(),
            JavaParser(),
            SqlParser(),
        ]

    def analyze(self, files: list[SourceFileInput]) -> CodeIntelligenceResult:
        parsed_files: list[FileIntelligence] = []

        for source in files:
            if not source.content or len(source.content.encode("utf-8")) > _MAX_FILE_BYTES:
                continue
            parser = self._select_parser(source.language, source.extension)
            if parser is None:
                continue
            file_intel = parser.parse(source.path, source.content)
            parsed_files.append(file_intel)

        api_endpoints = self._collect_api_endpoints(parsed_files)
        db_entities = self._collect_db_entities(parsed_files)
        relationships = build_relationships(parsed_files)

        result = CodeIntelligenceResult(
            files=parsed_files,
            api_endpoints=api_endpoints,
            db_entities=db_entities,
            relationships=relationships,
            summary=self._build_summary(parsed_files, api_endpoints, db_entities),
        )
        logger.info(
            "code_intelligence_analyzed",
            files=len(parsed_files),
            routes=len(api_endpoints),
            entities=len(db_entities),
            relationships=len(relationships),
        )
        return result

    def _select_parser(self, language: str | None, extension: str | None):
        for parser in self._parsers:
            if parser.supports(language=language, extension=extension):
                return parser
        return None

    def _collect_api_endpoints(
        self,
        files: list[FileIntelligence],
    ) -> list[ApiRouteDetection]:
        endpoints: list[ApiRouteDetection] = []
        seen: set[tuple[str, str]] = set()
        for file_intel in files:
            for route in file_intel.api_routes:
                key = (route.method, route.path)
                if key in seen:
                    continue
                seen.add(key)
                endpoints.append(route)
        return endpoints

    def _collect_db_entities(
        self,
        files: list[FileIntelligence],
    ) -> list[DbEntityDetection]:
        entities: list[DbEntityDetection] = []
        seen: set[tuple[str, str]] = set()
        for file_intel in files:
            for entity in file_intel.db_entities:
                key = (entity.name, entity.entity_type)
                if key in seen:
                    continue
                seen.add(key)
                entities.append(entity)
        return entities

    def _build_summary(
        self,
        files: list[FileIntelligence],
        routes: list[ApiRouteDetection],
        entities: list[DbEntityDetection],
    ) -> str:
        if not files:
            return "No analyzable source files were found for code intelligence."

        auth_files = sum(1 for file in files if file.auth_related)
        ai_files = sum(1 for file in files if file.ai_related)
        parts = [
            f"Analyzed {len(files)} source files statically without executing code.",
            f"Detected {len(routes)} API route patterns and {len(entities)} database entities.",
        ]
        if auth_files:
            parts.append(f"{auth_files} file(s) appear auth-related.")
        if ai_files:
            parts.append(f"{ai_files} file(s) appear AI/ML related.")
        parts.append("Confidence scores are included — lower scores mean less certainty.")
        return " ".join(parts)
