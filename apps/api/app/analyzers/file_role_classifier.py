"""Assign project_files.file_role based on path and detected stack."""

from __future__ import annotations

from app.analyzers.manifest_parsers import basename, normalize_path
from app.models.enums import FileRole
from app.schemas.tech_stack import TechStackSummarySchema


def infer_file_role(path: str, summary: TechStackSummarySchema) -> FileRole | None:
    norm = normalize_path(path).lower()
    name = basename(path)

    if name in {"dockerfile", "docker-compose.yml", "docker-compose.yaml"}:
        return FileRole.DEVOPS
    if ".github/workflows" in norm:
        return FileRole.DEVOPS
    if name.endswith(".csproj") or name.endswith(".sln"):
        return FileRole.BACKEND
    if name in {"package.json", "package-lock.json", "yarn.lock", "pnpm-lock.yaml"}:
        if summary.frontend.framework not in {"None", "Unknown"}:
            return FileRole.FRONTEND
        return FileRole.CONFIG
    backend_manifests = {
        "requirements.txt",
        "pyproject.toml",
        "pipfile",
        "pom.xml",
        "build.gradle",
        "build.gradle.kts",
    }
    if name in backend_manifests:
        return FileRole.BACKEND
    if name in {"schema.prisma", "prisma.schema"}:
        return FileRole.DATABASE
    if "/migrations/" in norm or name.endswith(".sql"):
        return FileRole.DATABASE
    if name in {"appsettings.json", ".env.example"}:
        return FileRole.CONFIG
    if name == "readme.md":
        return FileRole.DOCS

    if _is_frontend_path(norm, summary):
        return FileRole.FRONTEND
    if _is_backend_path(norm, summary):
        return FileRole.BACKEND
    if _is_ai_path(norm, summary):
        return FileRole.AI
    if _is_test_path(norm):
        return FileRole.TEST

    return None


def _is_frontend_path(path: str, summary: TechStackSummarySchema) -> bool:
    if summary.frontend.framework in {"None", "Unknown"}:
        return False
    markers = (
        "/components/",
        "/pages/",
        "/app/",
        "/src/app/",
        "/frontend/",
        "/client/",
        "/public/",
    )
    if any(marker in path for marker in markers):
        return True
    return path.endswith((".tsx", ".jsx", ".vue", ".svelte"))


def _is_backend_path(path: str, summary: TechStackSummarySchema) -> bool:
    if summary.backend.framework in {"None", "Unknown"}:
        return False
    markers = ("/api/", "/routes/", "/controllers/", "/backend/", "/server/", "/services/")
    if any(marker in path for marker in markers):
        return True
    return path.endswith(("main.py", "app.py", "manage.py", "program.cs", "startup.cs"))


def _is_ai_path(path: str, summary: TechStackSummarySchema) -> bool:
    if not summary.ai_ml.detected:
        return False
    markers = ("/ml/", "/ai/", "/models/", "/notebooks/", "/inference/")
    return any(marker in path for marker in markers)


def _is_test_path(path: str) -> bool:
    markers = ("/tests/", "/test/", "/__tests__/", ".spec.", ".test.")
    return any(marker in path for marker in markers)
