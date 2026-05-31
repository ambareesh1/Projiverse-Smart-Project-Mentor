"""C# regex-based code intelligence parser."""

from __future__ import annotations

import re

from app.analyzers.code_intelligence.types import (
    ApiRouteDetection,
    DetectedSymbol,
    ExternalCallDetection,
    FileIntelligence,
)

_USING = re.compile(r"using\s+([\w.]+)\s*;")
_CLASS = re.compile(r"(?:public|internal|private|protected)?\s*class\s+(\w+)")
_METHOD = re.compile(r"(?:public|private|protected|internal)\s+[\w<>\[\],\s]+\s+(\w+)\s*\(")
_HTTP_ATTR = re.compile(r"\[Http(Get|Post|Put|Patch|Delete)(?:\(\"([^\"]+)\"\))?\]")
_ROUTE_ATTR = re.compile(r"\[Route\(\"([^\"]+)\"\)\]")
_AUTH = re.compile(r"Authorize|JwtBearer|Authentication", re.IGNORECASE)
_CONFIG = re.compile(r"Configuration\[|IConfiguration|appsettings", re.IGNORECASE)


class CSharpParser:
    language = "csharp"

    def supports(self, *, language: str | None, extension: str | None) -> bool:
        return language == "csharp" or extension in {"cs"}

    def parse(self, file_path: str, content: str) -> FileIntelligence:
        result = FileIntelligence(file_path=file_path, language=self.language)
        result.auth_related = bool(_AUTH.search(content))
        result.imports = _USING.findall(content)

        if _CONFIG.search(content):
            result.external_calls.append(
                ExternalCallDetection(
                    target="appsettings_configuration",
                    call_type="config",
                    confidence_score=0.72,
                ),
            )

        base_route = ""
        route_match = _ROUTE_ATTR.search(content)
        if route_match:
            base_route = route_match.group(1).rstrip("/")

        for match in _HTTP_ATTR.finditer(content):
            method = match.group(1).upper()
            sub_path = match.group(2) or ""
            full_path = f"{base_route}/{sub_path}".replace("//", "/")
            if not full_path.startswith("/"):
                full_path = f"/{full_path}"
            result.api_routes.append(
                ApiRouteDetection(method=method, path=full_path, confidence_score=0.8),
            )

        path_lower = file_path.lower()
        for name in _CLASS.findall(content):
            if "controller" in path_lower or name.endswith("Controller"):
                kind = "controller"
            else:
                kind = "class"
            if name.endswith("Service"):
                kind = "service"
            if name.endswith("Repository"):
                kind = "repository"
            result.detected_symbols.append(
                DetectedSymbol(name=name, kind=kind, confidence_score=0.78),
            )

        for name in _METHOD.findall(content):
            if name in {symbol.name for symbol in result.detected_symbols}:
                continue
            kind = "controller" if "controller" in path_lower else "function"
            result.detected_symbols.append(
                DetectedSymbol(name=name, kind=kind, confidence_score=0.65),
            )

        return result
