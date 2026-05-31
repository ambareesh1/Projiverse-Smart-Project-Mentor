"""Python AST-based code intelligence parser."""

from __future__ import annotations

import ast
import re

from app.analyzers.code_intelligence.types import (
    ApiRouteDetection,
    DbEntityDetection,
    DetectedSymbol,
    ExternalCallDetection,
    FileIntelligence,
)

_AUTH_MARKERS = (
    "jwt",
    "oauth",
    "auth",
    "login",
    "get_current_user",
    "HTTPBearer",
    "OAuth2PasswordBearer",
)
_AI_MARKERS = ("torch", "tensorflow", "sklearn", "opencv", "cv2", "transformers", "keras")
_ENV_PATTERN = re.compile(r"os\.(?:environ|getenv)|process\.env|getenv\(")
_FASTAPI_ROUTE = re.compile(
    r"@(?:app|router)\.(get|post|put|patch|delete)\(\s*[\"']([^\"']+)[\"']",
    re.IGNORECASE,
)


class PythonParser:
    language = "python"

    def supports(self, *, language: str | None, extension: str | None) -> bool:
        return language == "python" or extension in {"py", "pyw"}

    def parse(self, file_path: str, content: str) -> FileIntelligence:
        result = FileIntelligence(file_path=file_path, language=self.language)
        lowered = content.lower()
        result.auth_related = any(marker in lowered for marker in _AUTH_MARKERS)
        result.ai_related = any(marker in lowered for marker in _AI_MARKERS)

        if _ENV_PATTERN.search(content):
            result.external_calls.append(
                ExternalCallDetection(
                    target="environment_variables",
                    call_type="config",
                    confidence_score=0.75,
                ),
            )

        for match in _FASTAPI_ROUTE.finditer(content):
            result.api_routes.append(
                ApiRouteDetection(
                    method=match.group(1).upper(),
                    path=match.group(2),
                    confidence_score=0.85,
                ),
            )

        try:
            tree = ast.parse(content)
        except SyntaxError:
            return result

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    result.imports.append(alias.name)
            elif isinstance(node, ast.ImportFrom):
                module = node.module or ""
                for alias in node.names:
                    result.imports.append(f"{module}.{alias.name}" if module else alias.name)
            elif isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
                kind = self._function_kind(node.name, file_path)
                route = self._fastapi_route_from_decorators(node)
                if route:
                    route.handler_name = node.name
                    result.api_routes.append(route)
                result.detected_symbols.append(
                    DetectedSymbol(
                        name=node.name,
                        kind=kind,
                        line=node.lineno,
                        confidence_score=0.9 if kind != "function" else 0.85,
                    ),
                )
            elif isinstance(node, ast.ClassDef):
                kind = self._class_kind(node.name, file_path, node)
                result.detected_symbols.append(
                    DetectedSymbol(
                        name=node.name,
                        kind=kind,
                        line=node.lineno,
                        confidence_score=0.88,
                    ),
                )
                if kind in {"model", "repository", "service", "controller"}:
                    result.db_entities.extend(self._sqlalchemy_entities(node, kind))

        return result

    def _function_kind(self, name: str, file_path: str) -> str:
        path = file_path.lower()
        if "controller" in path:
            return "controller"
        if "service" in path:
            return "service"
        if "repository" in path or "repo" in path:
            return "repository"
        if "middleware" in path:
            return "middleware"
        return "function"

    def _class_kind(self, name: str, file_path: str, node: ast.ClassDef) -> str:
        path = file_path.lower()
        bases = {self._base_name(base) for base in node.bases}
        if "Base" in bases or "Model" in name:
            return "model"
        if "controller" in path or name.endswith("Controller"):
            return "controller"
        if "service" in path or name.endswith("Service"):
            return "service"
        if "repository" in path or name.endswith("Repository"):
            return "repository"
        return "class"

    @staticmethod
    def _base_name(base: ast.expr) -> str:
        if isinstance(base, ast.Name):
            return base.id
        if isinstance(base, ast.Attribute):
            return base.attr
        return ""

    def _fastapi_route_from_decorators(
        self,
        node: ast.FunctionDef | ast.AsyncFunctionDef,
    ) -> ApiRouteDetection | None:
        for decorator in node.decorator_list:
            if not isinstance(decorator, ast.Call):
                continue
            func = decorator.func
            if not isinstance(func, ast.Attribute):
                continue
            if func.attr.lower() not in {"get", "post", "put", "patch", "delete"}:
                continue
            if not decorator.args or not isinstance(decorator.args[0], ast.Constant):
                continue
            if not isinstance(decorator.args[0].value, str):
                continue
            return ApiRouteDetection(
                method=func.attr.upper(),
                path=decorator.args[0].value,
                confidence_score=0.92,
            )
        return None

    def _sqlalchemy_entities(
        self,
        node: ast.ClassDef,
        kind: str,
    ) -> list[DbEntityDetection]:
        if kind != "model":
            return []
        fields = [
            stmt.target.id
            for stmt in node.body
            if isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name)
        ]
        return [
            DbEntityDetection(
                name=node.name,
                entity_type="model",
                confidence_score=0.8,
                fields=fields[:20],
            ),
        ]
