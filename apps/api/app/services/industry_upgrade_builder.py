"""Build industry upgrade recommendations from project analysis."""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.services.explanation_context import ExplanationContext

MATURITY_LABELS = {
    "basic_college_project": "Basic college project",
    "good_academic_project": "Good academic project",
    "industry_ready_foundation": "Industry-ready foundation",
    "production_ready": "Production-ready",
}


@dataclass(frozen=True)
class IndustryImprovementDraft:
    improvement_key: str
    area: str
    ui_group: str
    title: str
    why_it_matters: str
    how_to_add: str
    difficulty: str
    priority: str
    example_file_location: str
    already_present: bool = False


@dataclass(frozen=True)
class IndustryUpgradeDraft:
    maturity_level: str
    maturity_score: int
    encouragement: str
    present_areas: tuple[str, ...]
    improvements: tuple[IndustryImprovementDraft, ...]


def build_industry_upgrade(context: ExplanationContext) -> IndustryUpgradeDraft:
    paths = _collect_paths(context)
    corpus = _corpus(context, paths)
    detections = _detect_present_areas(context, paths, corpus)
    improvements = _build_improvements(context, paths, detections)
    present = tuple(sorted(detections.keys()))
    score = _compute_maturity_score(context, detections)
    level = _maturity_level(score, context)
    encouragement = _encouragement(context, level, present, improvements)

    return IndustryUpgradeDraft(
        maturity_level=level,
        maturity_score=score,
        encouragement=encouragement,
        present_areas=present,
        improvements=tuple(improvements),
    )


def _build_improvements(
    context: ExplanationContext,
    paths: list[str],
    detections: dict[str, str | None],
) -> list[IndustryImprovementDraft]:
    project = context.project_title
    backend_hint = _backend_hint(context, paths)
    api_hint = _api_hint(context, paths)
    db_hint = _db_hint(context, paths)
    config_hint = _config_hint(paths)

    specs: list[dict] = [
        {
            "improvement_key": "input-validation",
            "area": "validation",
            "ui_group": "code_quality",
            "title": "Add input validation",
            "why_it_matters": "Validation stops bad data before it reaches your database or business logic.",
            "how_to_add": (
                f"Use schema validation on API request bodies and forms in '{project}'. "
                "Reject invalid input with clear 400 responses."
            ),
            "difficulty": "beginner_friendly",
            "priority": "high",
            "example_file_location": api_hint or backend_hint or "backend/routes or API handlers",
            "detect_key": "validation",
        },
        {
            "improvement_key": "error-handling",
            "area": "error_handling",
            "ui_group": "code_quality",
            "title": "Improve error handling",
            "why_it_matters": "Consistent error responses help users and make debugging much faster.",
            "how_to_add": (
                "Add centralized exception handlers or middleware. "
                "Return safe messages to clients while logging details on the server."
            ),
            "difficulty": "beginner_friendly",
            "priority": "high",
            "example_file_location": _find_path(paths, "exception", "error", "middleware") or backend_hint,
            "detect_key": "error_handling",
        },
        {
            "improvement_key": "authentication",
            "area": "authentication",
            "ui_group": "security",
            "title": "Add authentication",
            "why_it_matters": "Authentication verifies who is using your app — expected in real-world products.",
            "how_to_add": (
                "Add login with JWT or sessions. Protect private routes and store credentials securely."
            ),
            "difficulty": "advanced",
            "priority": "high" if context.has_backend else "optional",
            "example_file_location": _find_path(paths, "auth", "login", "jwt") or "backend/auth or middleware",
            "detect_key": "authentication",
            "applicable": context.has_backend,
        },
        {
            "improvement_key": "authorization",
            "area": "authorization",
            "ui_group": "security",
            "title": "Add role-based authorization",
            "why_it_matters": "Authorization controls what each user can do — admin vs student, for example.",
            "how_to_add": (
                "Define roles or permissions and check them in route guards or middleware "
                "before sensitive actions run."
            ),
            "difficulty": "advanced",
            "priority": "medium",
            "example_file_location": _find_path(paths, "role", "permission", "rbac") or backend_hint,
            "detect_key": "authorization",
            "applicable": context.has_backend,
        },
        {
            "improvement_key": "structured-logging",
            "area": "logging",
            "ui_group": "code_quality",
            "title": "Add structured logging",
            "why_it_matters": "Logs help you trace bugs in production and prove your app is maintainable.",
            "how_to_add": (
                "Replace print statements with a logging library. "
                "Include request IDs and log levels (info, warning, error)."
            ),
            "difficulty": "beginner_friendly",
            "priority": "high",
            "example_file_location": _find_path(paths, "logging", "logger", "log.") or backend_hint,
            "detect_key": "logging",
        },
        {
            "improvement_key": "automated-tests",
            "area": "testing",
            "ui_group": "code_quality",
            "title": "Add automated tests",
            "why_it_matters": "Tests protect your grade demo and show industry discipline to interviewers.",
            "how_to_add": (
                "Start with a few unit tests for core logic and one integration test for a main API flow."
            ),
            "difficulty": "beginner_friendly",
            "priority": "high",
            "example_file_location": _find_path(paths, "test", "spec.", "__tests__") or "tests/ folder",
            "detect_key": "testing",
        },
        {
            "improvement_key": "docker",
            "area": "docker",
            "ui_group": "deployment",
            "title": "Containerize with Docker",
            "why_it_matters": "Docker makes your project run the same way on any machine — great for demos and hiring.",
            "how_to_add": (
                "Add a Dockerfile for the backend and optionally docker-compose for app + database."
            ),
            "difficulty": "beginner_friendly",
            "priority": "medium",
            "example_file_location": _find_path(paths, "dockerfile", "docker-compose") or "Dockerfile at project root",
            "detect_key": "docker",
        },
        {
            "improvement_key": "ci-cd",
            "area": "ci_cd",
            "ui_group": "deployment",
            "title": "Add CI/CD pipeline",
            "why_it_matters": "CI/CD runs tests and builds automatically — a strong signal of professional workflow.",
            "how_to_add": (
                "Create a GitHub Actions (or similar) workflow that runs tests on every push."
            ),
            "difficulty": "advanced",
            "priority": "medium",
            "example_file_location": _find_path(paths, ".github/workflows", "gitlab-ci", "jenkinsfile") or ".github/workflows/ci.yml",
            "detect_key": "ci_cd",
        },
        {
            "improvement_key": "database-indexing",
            "area": "database_indexing",
            "ui_group": "scalability",
            "title": "Add database indexes",
            "why_it_matters": "Indexes speed up frequent queries as your data grows.",
            "how_to_add": (
                "Identify columns used in WHERE and JOIN clauses, then add indexes via migrations."
            ),
            "difficulty": "advanced",
            "priority": "medium",
            "example_file_location": db_hint or "database migrations or model definitions",
            "detect_key": "database_indexing",
            "applicable": context.has_database,
        },
        {
            "improvement_key": "security-hardening",
            "area": "security",
            "ui_group": "security",
            "title": "Harden security basics",
            "why_it_matters": "Small security steps prevent common vulnerabilities in real deployments.",
            "how_to_add": (
                "Use environment variables for secrets, enable HTTPS in production, "
                "and validate/sanitize all user input."
            ),
            "difficulty": "beginner_friendly",
            "priority": "high",
            "example_file_location": config_hint or ".env.example and security middleware",
            "detect_key": "security",
        },
        {
            "improvement_key": "monitoring",
            "area": "monitoring",
            "ui_group": "scalability",
            "title": "Add health checks and monitoring",
            "why_it_matters": "Monitoring shows whether your app is healthy — essential beyond college demos.",
            "how_to_add": (
                "Add /health endpoints and optional tools like Sentry or Prometheus for errors and metrics."
            ),
            "difficulty": "advanced",
            "priority": "optional",
            "example_file_location": _find_path(paths, "health", "sentry", "prometheus", "metrics") or "backend health route",
            "detect_key": "monitoring",
        },
        {
            "improvement_key": "caching",
            "area": "caching",
            "ui_group": "scalability",
            "title": "Add caching for heavy reads",
            "why_it_matters": "Caching reduces load and improves response time for popular data.",
            "how_to_add": (
                "Cache expensive API responses with Redis or in-memory cache with a sensible TTL."
            ),
            "difficulty": "advanced",
            "priority": "optional",
            "example_file_location": _find_path(paths, "redis", "cache") or "backend cache layer",
            "detect_key": "caching",
        },
        {
            "improvement_key": "api-docs",
            "area": "api_documentation",
            "ui_group": "code_quality",
            "title": "Document your API",
            "why_it_matters": "API docs help teammates, evaluators, and future you understand endpoints quickly.",
            "how_to_add": (
                "Generate OpenAPI/Swagger docs from your backend framework or maintain a README API section."
            ),
            "difficulty": "beginner_friendly",
            "priority": "medium",
            "example_file_location": _find_path(paths, "openapi", "swagger", "redoc") or api_hint or "API README section",
            "detect_key": "api_documentation",
            "applicable": context.has_backend,
        },
    ]

    results: list[IndustryImprovementDraft] = []
    for spec in specs:
        if spec.get("applicable", True) is False:
            continue
        detect_key = spec["detect_key"]
        present = detect_key in detections
        results.append(
            IndustryImprovementDraft(
                improvement_key=spec["improvement_key"],
                area=spec["area"],
                ui_group=spec["ui_group"],
                title=spec["title"],
                why_it_matters=spec["why_it_matters"],
                how_to_add=spec["how_to_add"],
                difficulty=spec["difficulty"],
                priority=spec["priority"] if not present else "optional",
                example_file_location=detections.get(detect_key) or spec["example_file_location"],
                already_present=present,
            ),
        )
    return results


def _detect_present_areas(
    context: ExplanationContext,
    paths: list[str],
    corpus: str,
) -> dict[str, str | None]:
    detections: dict[str, str | None] = {}

    detections["validation"] = _find_path(
        paths,
        "pydantic",
        "schema",
        "validator",
        "validation",
        "zod",
        "joi",
        "class-validator",
    ) or (_has_pattern(corpus, r"\bvalidat") and backend_hint_path(context, paths))

    detections["error_handling"] = _find_path(
        paths,
        "exception_handler",
        "exception_handlers",
        "error_handler",
        "errorhandler",
        "middleware/error",
    ) or (_has_pattern(corpus, r"exception.?handler|error.?handler") and backend_hint_path(context, paths))

    if context.has_auth or context.tech_stack_summary.auth.detected:
        detections["authentication"] = _find_path(paths, "auth", "login", "jwt", "session", "passport") or "auth module detected"
    else:
        detections["authentication"] = _find_path(paths, "auth", "login", "jwt", "session", "passport")

    detections["authorization"] = _find_path(
        paths,
        "role",
        "permission",
        "rbac",
        "authorize",
        "authorization",
    )

    detections["logging"] = _find_path(
        paths,
        "logging",
        "logger",
        "winston",
        "pino",
        "loguru",
        "structlog",
    ) or (_has_pattern(corpus, r"\blogging\b|\blogger\b") and backend_hint_path(context, paths))

    detections["testing"] = _find_path(
        paths,
        "/tests/",
        "/test/",
        "pytest",
        "jest",
        "vitest",
        "spec.ts",
        "spec.js",
        "_test.",
        ".test.",
    )

    if context.has_devops or context.tech_stack_summary.devops.docker:
        detections["docker"] = _find_path(paths, "dockerfile", "docker-compose") or "Docker detected in stack"
    else:
        detections["docker"] = _find_path(paths, "dockerfile", "docker-compose")

    if context.tech_stack_summary.devops.ci_cd:
        detections["ci_cd"] = _find_path(paths, ".github/workflows", "gitlab-ci", "jenkinsfile", "azure-pipelines") or "CI/CD detected in stack"
    else:
        detections["ci_cd"] = _find_path(paths, ".github/workflows", "gitlab-ci", "jenkinsfile", "azure-pipelines")

    detections["database_indexing"] = _find_path(
        paths,
        "index",
        "migration",
        "alembic",
        "prisma",
    ) if context.has_database else None

    detections["security"] = _find_path(
        paths,
        "cors",
        "helmet",
        "rate_limit",
        "ratelimit",
        "security",
        ".env.example",
    ) or (_has_pattern(corpus, r"secret|env.?var|cors|helmet") and config_hint_path(paths))

    detections["monitoring"] = _find_path(
        paths,
        "health",
        "sentry",
        "prometheus",
        "metrics",
        "opentelemetry",
    )

    detections["caching"] = _find_path(paths, "redis", "cache", "memcached")

    detections["api_documentation"] = _find_path(
        paths,
        "openapi",
        "swagger",
        "redoc",
        "api-docs",
    ) or (_has_pattern(corpus, r"openapi|swagger|redoc") and api_hint_path(context, paths))

    return {key: value for key, value in detections.items() if value}


def _compute_maturity_score(context: ExplanationContext, detections: dict[str, str | None]) -> int:
    applicable = _applicable_areas(context)
    if not applicable:
        return 35
    present_count = sum(1 for area in applicable if area in detections)
    base = int(round((present_count / len(applicable)) * 70))

    bonus = 0
    if context.has_frontend and context.has_backend:
        bonus += 10
    if context.has_database:
        bonus += 5
    if context.api_endpoints_text.strip() and "Not detected" not in context.api_endpoints_text:
        bonus += 5
    if len(context.modules_text.splitlines()) >= 2:
        bonus += 5

    return min(100, base + bonus)


def _maturity_level(score: int, context: ExplanationContext) -> str:
    if score >= 80:
        return "production_ready"
    if score >= 60:
        return "industry_ready_foundation"
    if score >= 40 or (context.has_frontend and context.has_backend):
        return "good_academic_project"
    return "basic_college_project"


def _encouragement(
    context: ExplanationContext,
    level: str,
    present: tuple[str, ...],
    improvements: list[IndustryImprovementDraft],
) -> str:
    project = context.project_title
    label = MATURITY_LABELS.get(level, level)
    missing = [item for item in improvements if not item.already_present]
    high_priority = [item for item in missing if item.priority == "high"]

    if level == "production_ready":
        return (
            f"Excellent work — '{project}' already shows many industry practices. "
            "You can polish a few optional items to stand out even more in interviews."
        )
    if level == "industry_ready_foundation":
        return (
            f"Your project '{project}' is a strong {label.lower()}. "
            "You are close to production quality — focus on the high-priority items below to level up."
        )
    if level == "good_academic_project":
        return (
            f"Your project is good for college submission. '{project}' has solid academic foundations. "
            f"To make it industry-level, you can add {len(high_priority) or 'a few'} practical improvements below — "
            "start with validation, error handling, and tests."
        )
    return (
        f"Your project '{project}' is a workable college project with clear room to grow. "
        "That is completely normal — pick one high-priority improvement this week and build from there."
    )


def _applicable_areas(context: ExplanationContext) -> list[str]:
    areas = [
        "validation",
        "error_handling",
        "logging",
        "testing",
        "docker",
        "ci_cd",
        "security",
        "monitoring",
        "caching",
    ]
    if context.has_backend:
        areas.extend(["authentication", "authorization", "api_documentation"])
    if context.has_database:
        areas.append("database_indexing")
    return areas


def _collect_paths(context: ExplanationContext) -> list[str]:
    paths: list[str] = []
    for line in context.file_summary_text.splitlines():
        match = re.match(r"^\-\s+(.+?)\s+\(role:", line.strip())
        if match:
            paths.append(match.group(1).strip())
    return paths


def _corpus(context: ExplanationContext, paths: list[str]) -> str:
    return "\n".join(
        [
            context.tech_stack_text,
            context.structure_text,
            context.modules_text,
            context.api_endpoints_text,
            context.code_intelligence_text,
            " ".join(paths),
        ],
    ).lower()


def _find_path(paths: list[str], *needles: str) -> str | None:
    for path in paths:
        lower = path.lower().replace("\\", "/")
        for needle in needles:
            if needle.lower() in lower:
                return path
    return None


def _has_pattern(text: str, pattern: str) -> bool:
    return re.search(pattern, text, re.IGNORECASE) is not None


def backend_hint_path(context: ExplanationContext, paths: list[str]) -> str | None:
    return _backend_hint(context, paths)


def _backend_hint(context: ExplanationContext, paths: list[str]) -> str:
    found = _find_path(paths, "backend", "server", "api/", "routes", "controllers")
    if found:
        return found
    if context.has_backend:
        fw = context.tech_stack_summary.backend.framework
        return f"backend/ ({fw} handlers)"
    return "backend source folder"


def _api_hint(context: ExplanationContext, paths: list[str]) -> str:
    if context.api_endpoints_text.strip() and "Not detected" not in context.api_endpoints_text:
        first = context.api_endpoints_text.strip().splitlines()[0]
        file_match = re.search(r"file:\s*([^)]+)", first)
        if file_match:
            return file_match.group(1).strip()
    return _find_path(paths, "routes", "router", "api", "controller") or _backend_hint(context, paths)


def api_hint_path(context: ExplanationContext, paths: list[str]) -> str | None:
    hint = _api_hint(context, paths)
    return hint if hint else None


def _db_hint(context: ExplanationContext, paths: list[str]) -> str:
    if context.db_entities_text.strip() and "Not detected" not in context.db_entities_text:
        first = context.db_entities_text.strip().splitlines()[0]
        file_match = re.search(r"file:\s*([^)]+)", first)
        if file_match:
            return file_match.group(1).strip()
    return _find_path(paths, "models", "migration", "schema", "entity") or "database models folder"


def _config_hint(paths: list[str]) -> str:
    return _find_path(paths, ".env.example", "config", "settings") or ".env.example"


def config_hint_path(paths: list[str]) -> str | None:
    return _config_hint(paths)
