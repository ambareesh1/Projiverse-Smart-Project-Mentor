"""JavaScript/TypeScript regex-based code intelligence parser."""

from __future__ import annotations

import re

from app.analyzers.code_intelligence.types import (
    ApiRouteDetection,
    DetectedSymbol,
    ExternalCallDetection,
    FileIntelligence,
)

_IMPORT = re.compile(r"""import\s+(?:[\w*\s{},]+?\s+from\s+)?['"]([^'"]+)['"]""")
_EXPORT = re.compile(
    r"export\s+(?:default\s+)?(?:async\s+)?(?:function|class|const|let)\s+(\w+)",
)
_FUNCTION = re.compile(r"(?:async\s+)?function\s+(\w+)")
_ARROW_COMPONENT = re.compile(r"(?:export\s+)?const\s+([A-Z]\w*)\s*=\s*(?:\([^)]*\)|[^=]+)\s*=>")
_CLASS = re.compile(r"class\s+(\w+)")
_EXPRESS_ROUTE = re.compile(
    r"(?:app|router)\.(get|post|put|patch|delete)\(\s*['\"`]([^'\"`]+)['\"`]",
    re.IGNORECASE,
)
_FETCH = re.compile(r"""fetch\(\s*['"`]([^'"`]+)['"`]""")
_AXIOS = re.compile(r"""axios\.(get|post|put|patch|delete)\(\s*['"`]([^'"`]+)['"`]""")
_AUTH = re.compile(r"jwt|auth|login|passport|Bearer", re.IGNORECASE)
_AI = re.compile(r"tensorflow|@tensorflow|brain\.js|ml5", re.IGNORECASE)
_ENV = re.compile(r"process\.env\.|import\.meta\.env")


class JavaScriptParser:
    language = "javascript"

    def supports(self, *, language: str | None, extension: str | None) -> bool:
        if language in {"javascript", "typescript", "jsx", "tsx"}:
            return True
        return extension in {"js", "jsx", "ts", "tsx", "mjs", "cjs"}

    def parse(self, file_path: str, content: str) -> FileIntelligence:
        lang = "typescript" if file_path.endswith((".ts", ".tsx")) else "javascript"
        result = FileIntelligence(file_path=file_path, language=lang)
        result.auth_related = bool(_AUTH.search(content))
        result.ai_related = bool(_AI.search(content))

        result.imports = _IMPORT.findall(content)
        result.exports = _EXPORT.findall(content)

        if _ENV.search(content):
            result.external_calls.append(
                ExternalCallDetection(
                    target="environment_variables",
                    call_type="config",
                    confidence_score=0.7,
                ),
            )

        for method, path in _EXPRESS_ROUTE.findall(content):
            result.api_routes.append(
                ApiRouteDetection(
                    method=method.upper(),
                    path=path,
                    confidence_score=0.82,
                ),
            )

        for url in _FETCH.findall(content):
            result.external_calls.append(
                ExternalCallDetection(target=url, call_type="http", confidence_score=0.75),
            )
        for method, url in _AXIOS.findall(content):
            result.external_calls.append(
                ExternalCallDetection(
                    target=url,
                    call_type=f"http_{method.lower()}",
                    confidence_score=0.78,
                ),
            )

        seen: set[str] = set()
        for pattern, kind, confidence in (
            (_FUNCTION, "function", 0.8),
            (_CLASS, "class", 0.82),
            (_ARROW_COMPONENT, "react_component", 0.7),
        ):
            for name in pattern.findall(content):
                if name in seen:
                    continue
                seen.add(name)
                symbol_kind = self._refine_kind(name, file_path, kind)
                result.detected_symbols.append(
                    DetectedSymbol(
                        name=name,
                        kind=symbol_kind,
                        confidence_score=confidence,
                    ),
                )

        return result

    def _refine_kind(self, name: str, file_path: str, default: str) -> str:
        path = file_path.lower()
        if default == "react_component" or (name[0].isupper() and "/components/" in path):
            return "react_component"
        if "service" in path or name.endswith("Service"):
            return "service"
        if "controller" in path or name.endswith("Controller"):
            return "controller"
        if "repository" in path or name.endswith("Repository"):
            return "repository"
        return default
