"""Project analysis context for explanation generation."""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.models.enums import ExplanationSectionType, FileRole
from app.repositories.project_child_repository import (
    ProjectApiEndpointRepository,
    ProjectDatabaseEntityRepository,
    ProjectExplanationRepository,
    ProjectFileRepository,
    ProjectModuleRepository,
    ProjectRelationshipRepository,
)
from app.repositories.project_repository import ProjectRepository
from app.schemas.tech_stack import TechStackSummarySchema


@dataclass
class ExplanationContext:
    project_id: uuid.UUID
    project_title: str
    project_description: str | None
    tech_stack_summary: TechStackSummarySchema
    tech_stack_text: str
    structure_text: str
    modules_text: str
    api_endpoints_text: str
    db_entities_text: str
    relationships_text: str
    code_intelligence_text: str
    file_summary_text: str
    languages: str
    has_frontend: bool
    has_backend: bool
    has_database: bool
    has_ai: bool
    has_auth: bool
    has_devops: bool

    def to_context_block(self) -> str:
        return (
            f"Project: {self.project_title}\n"
            f"Description: {self.project_description or 'Not provided'}\n"
            f"Tech stack:\n{self.tech_stack_text}\n\n"
            f"Structure:\n{self.structure_text}\n\n"
            f"Modules:\n{self.modules_text}\n\n"
            f"API endpoints:\n{self.api_endpoints_text}\n\n"
            f"Database entities:\n{self.db_entities_text}\n\n"
            f"Relationships:\n{self.relationships_text}\n\n"
            f"Code intelligence:\n{self.code_intelligence_text}\n\n"
            f"Important files:\n{self.file_summary_text}\n"
        )


class ExplanationContextBuilder:
    """Assembles grounded project context from persisted analysis data."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.projects = ProjectRepository(db)
        self.explanations = ProjectExplanationRepository(db)
        self.modules = ProjectModuleRepository(db)
        self.files = ProjectFileRepository(db)
        self.api_endpoints = ProjectApiEndpointRepository(db)
        self.db_entities = ProjectDatabaseEntityRepository(db)
        self.relationships = ProjectRelationshipRepository(db)

    def build(self, project_id: uuid.UUID) -> ExplanationContext:
        project = self.projects.get_by_id(project_id)
        if project is None:
            raise ValueError(f"Project not found: {project_id}")

        tech_stack = self._load_tech_stack(project.tech_stack_summary)
        structure_text = self._load_structure_text(project_id)
        modules_text = self._format_modules(project_id)
        api_text = self._format_api_endpoints(project_id)
        db_text = self._format_db_entities(project_id)
        rel_text = self._format_relationships(project_id)
        intel_text = self._load_code_intelligence_text(project_id)
        file_text = self._format_files(project_id)
        languages = self._collect_languages(project_id)

        return ExplanationContext(
            project_id=project_id,
            project_title=project.title,
            project_description=project.description,
            tech_stack_summary=tech_stack,
            tech_stack_text=self._format_tech_stack(tech_stack),
            structure_text=structure_text,
            modules_text=modules_text,
            api_endpoints_text=api_text,
            db_entities_text=db_text,
            relationships_text=rel_text,
            code_intelligence_text=intel_text,
            file_summary_text=file_text,
            languages=languages,
            has_frontend=self._has_frontend(tech_stack),
            has_backend=self._has_backend(tech_stack),
            has_database=self._has_database(tech_stack),
            has_ai=tech_stack.ai_ml.detected,
            has_auth=tech_stack.auth.detected,
            has_devops=tech_stack.devops.docker or bool(tech_stack.devops.ci_cd),
        )

    def _load_tech_stack(self, raw: dict | None) -> TechStackSummarySchema:
        if not raw:
            return TechStackSummarySchema()
        return TechStackSummarySchema.model_validate(raw)

    def _load_structure_text(self, project_id: uuid.UUID) -> str:
        section = self.explanations.get_by_section(
            project_id,
            ExplanationSectionType.STRUCTURE,
        )
        if section is None:
            return "Not detected in this project."
        if section.content_json:
            student = section.content_json.get("student_explanation")
            if student:
                return str(student)
        return section.simple_explanation

    def _load_code_intelligence_text(self, project_id: uuid.UUID) -> str:
        section = self.explanations.get_by_section(
            project_id,
            ExplanationSectionType.CODE_FLOW,
        )
        if section is None:
            return "Not detected in this project."
        if section.content_json:
            summary = section.content_json.get("summary")
            if summary:
                return str(summary)
        return section.simple_explanation

    def _format_tech_stack(self, tech_stack: TechStackSummarySchema) -> str:
        return tech_stack.natural_language_summary or json.dumps(
            tech_stack.model_dump(),
            indent=2,
        )

    def _format_modules(self, project_id: uuid.UUID) -> str:
        rows = self.modules.list_all_by_project(project_id)
        if not rows:
            return "Not detected in this project."
        lines = [
            f"- {item.name} ({item.module_type.value}): {item.description or 'No description'}"
            for item in rows
        ]
        return "\n".join(lines)

    def _format_api_endpoints(self, project_id: uuid.UUID) -> str:
        rows = self.api_endpoints.list_all_by_project(project_id)
        if not rows:
            return "Not detected in this project."
        lines = [
            f"- {item.method} {item.path} (handler: {item.handler_name or 'unknown'}, "
            f"file: {item.controller_file or 'unknown'})"
            for item in rows[:40]
        ]
        return "\n".join(lines)

    def _format_db_entities(self, project_id: uuid.UUID) -> str:
        rows = self.db_entities.list_all_by_project(project_id)
        if not rows:
            return "Not detected in this project."
        lines = [
            (
                f"- {item.entity_name} ({item.entity_type.value}, "
                f"file: {item.source_file or 'unknown'})"
            )
            for item in rows[:40]
        ]
        return "\n".join(lines)

    def _format_relationships(self, project_id: uuid.UUID) -> str:
        rows = self.relationships.list_all_by_project(project_id)
        if not rows:
            return "Not detected in this project."
        lines = [
            f"- {item.source_name} ({item.source_file or '?'}) "
            f"{item.relation_type.value} {item.target_name} ({item.target_file or '?'})"
            for item in rows[:40]
        ]
        return "\n".join(lines)

    def _format_files(self, project_id: uuid.UUID) -> str:
        rows = self.files.list_all_by_project(project_id)
        if not rows:
            return "Not detected in this project."
        important = [
            item
            for item in rows
            if item.file_role
            in {
                FileRole.FRONTEND,
                FileRole.BACKEND,
                FileRole.DATABASE,
                FileRole.CONFIG,
                FileRole.AI,
            }
        ][:30]
        if not important:
            important = rows[:20]
        lines = [
            f"- {item.path} (role: {item.file_role.value if item.file_role else 'unknown'}, "
            f"lang: {item.language or 'unknown'})"
            for item in important
        ]
        return "\n".join(lines)

    def _collect_languages(self, project_id: uuid.UUID) -> str:
        rows = self.files.list_all_by_project(project_id)
        langs = sorted({item.language for item in rows if item.language})
        return ", ".join(langs) if langs else "Not detected in this project."

    @staticmethod
    def _has_frontend(tech_stack: TechStackSummarySchema) -> bool:
        return tech_stack.frontend.framework != "Unknown"

    @staticmethod
    def _has_backend(tech_stack: TechStackSummarySchema) -> bool:
        return tech_stack.backend.framework != "Unknown"

    @staticmethod
    def _has_database(tech_stack: TechStackSummarySchema) -> bool:
        return tech_stack.database.type != "Unknown"
