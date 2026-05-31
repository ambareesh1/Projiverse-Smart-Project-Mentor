"""Natural-language summary from detected tech stack."""

from __future__ import annotations

from app.schemas.tech_stack import TechStackSummarySchema


def build_natural_language_summary(summary: TechStackSummarySchema) -> str:
    parts: list[str] = []

    frontend = _describe_frontend(summary)
    if frontend:
        parts.append(frontend)

    backend = _describe_backend(summary)
    if backend:
        parts.append(backend)

    database = _describe_database(summary)
    if database:
        parts.append(database)

    ai = _describe_ai(summary)
    if ai:
        parts.append(ai)

    auth = _describe_auth(summary)
    if auth:
        parts.append(auth)

    devops = _describe_devops(summary)
    if devops:
        parts.append(devops)

    if not parts:
        return "Insufficient evidence was found to confidently describe this project's tech stack."

    body = ", ".join(parts[:-1])
    if len(parts) == 1:
        return f"This project appears to use {parts[0]}."
    return f"This project appears to use {body}, and {parts[-1]}."


def _describe_frontend(summary: TechStackSummarySchema) -> str | None:
    fw = summary.frontend.framework
    if fw in (None, "None", "Unknown"):
        return None
    lang = summary.frontend.language
    if lang not in (None, "Unknown"):
        return f"{fw} ({lang}) for the frontend"
    return f"{fw} for the frontend"


def _describe_backend(summary: TechStackSummarySchema) -> str | None:
    fw = summary.backend.framework
    if fw in (None, "None", "Unknown"):
        return None
    lang = summary.backend.language
    if lang not in (None, "Unknown"):
        return f"{fw} ({lang}) for the backend"
    return f"{fw} for the backend"


def _describe_database(summary: TechStackSummarySchema) -> str | None:
    db_type = summary.database.type
    if db_type in (None, "Unknown"):
        return None
    return f"{db_type} for the database"


def _describe_ai(summary: TechStackSummarySchema) -> str | None:
    if not summary.ai_ml.detected or not summary.ai_ml.libraries:
        return None
    libs = ", ".join(summary.ai_ml.libraries[:3])
    return f"{libs} for AI/ML"


def _describe_auth(summary: TechStackSummarySchema) -> str | None:
    if not summary.auth.detected:
        return None
    auth_type = summary.auth.type
    if auth_type in (None, "Unknown"):
        return "authentication components"
    return f"{auth_type} for authentication"


def _describe_devops(summary: TechStackSummarySchema) -> str | None:
    hints: list[str] = []
    if summary.devops.docker:
        hints.append("Docker")
    if summary.devops.kubernetes:
        hints.append("Kubernetes")
    hints.extend(summary.devops.ci_cd)
    if not hints:
        return None
    return f"{'/'.join(hints)} for DevOps"
