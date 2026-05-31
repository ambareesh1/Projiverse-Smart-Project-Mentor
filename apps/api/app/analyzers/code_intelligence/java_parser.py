"""Java regex-based code intelligence parser."""

from __future__ import annotations

import re

from app.analyzers.code_intelligence.types import (
    ApiRouteDetection,
    DetectedSymbol,
    FileIntelligence,
)

_IMPORT = re.compile(r"import\s+([\w.]+)\s*;")
_CLASS = re.compile(r"(?:public|private|protected)?\s*class\s+(\w+)")
_MAPPING = re.compile(
    r"@(?P<method>Get|Post|Put|Patch|Delete)Mapping\(\s*(?:value\s*=\s*)?\"(?P<path>[^\"]+)\"",
    re.IGNORECASE,
)


class JavaParser:
    language = "java"

    def supports(self, *, language: str | None, extension: str | None) -> bool:
        return language == "java" or extension in {"java"}

    def parse(self, file_path: str, content: str) -> FileIntelligence:
        result = FileIntelligence(file_path=file_path, language=self.language)
        result.imports = _IMPORT.findall(content)
        result.auth_related = "PreAuthorize" in content or "Security" in content

        for match in _MAPPING.finditer(content):
            result.api_routes.append(
                ApiRouteDetection(
                    method=match.group("method").upper(),
                    path=match.group("path"),
                    confidence_score=0.75,
                ),
            )

        path_lower = file_path.lower()
        for name in _CLASS.findall(content):
            kind = "class"
            if name.endswith("Controller"):
                kind = "controller"
            elif name.endswith("Service"):
                kind = "service"
            elif name.endswith("Repository"):
                kind = "repository"
            elif "entity" in path_lower or name.endswith("Entity"):
                kind = "model"
            result.detected_symbols.append(
                DetectedSymbol(name=name, kind=kind, confidence_score=0.76),
            )

        return result
