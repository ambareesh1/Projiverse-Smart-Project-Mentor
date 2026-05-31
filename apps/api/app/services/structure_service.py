"""Project structure analysis orchestration — analyze, persist, and serve."""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.analyzers.project_structure_analyzer_service import (
    ProjectFileInput,
    ProjectStructureAnalyzerService,
    StructureAnalysisResult,
    TreeNodeData,
)
from app.core.exceptions import ProjectNotFoundError
from app.core.logging import get_logger
from app.models.enums import ExplanationSectionType
from app.models.project_analysis import ProjectModule
from app.repositories.project_child_repository import (
    ProjectExplanationRepository,
    ProjectFileRepository,
    ProjectModuleRepository,
)
from app.repositories.project_repository import ProjectRepository
from app.schemas.project_entities import ProjectModuleRead
from app.schemas.structure import (
    ImportantFileSchema,
    ProjectStructureResponse,
    ProjectStructureSchema,
    StructureModuleSchema,
    StructureTreeNodeSchema,
)

logger = get_logger(__name__)


class StructureService:
    """Runs structure analysis and persists modules and explanations."""

    def __init__(
        self,
        db: Session,
        *,
        analyzer: ProjectStructureAnalyzerService | None = None,
    ) -> None:
        self.db = db
        self.analyzer = analyzer or ProjectStructureAnalyzerService()
        self.projects = ProjectRepository(db)
        self.files = ProjectFileRepository(db)
        self.modules = ProjectModuleRepository(db)
        self.explanations = ProjectExplanationRepository(db)

    def get_structure(
        self,
        project_id: uuid.UUID,
        *,
        refresh: bool = False,
    ) -> ProjectStructureResponse:
        project = self.projects.get_by_id(project_id)
        if project is None:
            raise ProjectNotFoundError(str(project_id))

        if not refresh:
            cached = self._load_cached_structure(project_id)
            if cached is not None:
                persisted = self.modules.list_all_by_project(project_id)
                return ProjectStructureResponse(
                    project_id=str(project_id),
                    structure=cached,
                    persisted_modules=[
                        ProjectModuleRead.model_validate(item) for item in persisted
                    ],
                )

        analysis = self._analyze_project_files(project_id)
        structure = self._to_schema(analysis)
        self._persist(project_id, analysis, structure)
        persisted = self.modules.list_all_by_project(project_id)

        return ProjectStructureResponse(
            project_id=str(project_id),
            structure=structure,
            persisted_modules=[ProjectModuleRead.model_validate(item) for item in persisted],
        )

    def analyze_and_persist(self, project_id: uuid.UUID) -> ProjectStructureSchema:
        project = self.projects.get_by_id(project_id)
        if project is None:
            raise ProjectNotFoundError(str(project_id))

        analysis = self._analyze_project_files(project_id)
        structure = self._to_schema(analysis)
        self._persist(project_id, analysis, structure)
        return structure

    def _analyze_project_files(self, project_id: uuid.UUID) -> StructureAnalysisResult:
        file_records = self.files.list_all_by_project(project_id)
        inputs = [
            ProjectFileInput(
                path=record.path,
                file_name=record.file_name,
                file_role=record.file_role.value if record.file_role else None,
            )
            for record in file_records
        ]
        return self.analyzer.analyze(inputs)

    def _persist(
        self,
        project_id: uuid.UUID,
        analysis: StructureAnalysisResult,
        structure: ProjectStructureSchema,
    ) -> None:
        self.modules.replace_for_project(
            project_id,
            [
                ProjectModule(
                    project_id=project_id,
                    name=module.name,
                    module_type=module.module_type,
                    description=module.description,
                    related_files=module.related_files,
                )
                for module in analysis.modules
            ],
        )
        self.explanations.upsert_section(
            project_id=project_id,
            section_type=ExplanationSectionType.STRUCTURE,
            title="Project Structure",
            simple_explanation=analysis.student_explanation,
            content_json=structure.model_dump(),
            display_order=2,
        )
        self.db.commit()
        logger.info("structure_persisted", project_id=str(project_id))

    def _load_cached_structure(self, project_id: uuid.UUID) -> ProjectStructureSchema | None:
        explanation = self.explanations.get_by_section(
            project_id,
            ExplanationSectionType.STRUCTURE,
        )
        if explanation is None or not explanation.content_json:
            return None
        payload = dict(explanation.content_json)
        payload["student_explanation"] = explanation.simple_explanation
        return ProjectStructureSchema.model_validate(payload)

    def _to_schema(self, analysis: StructureAnalysisResult) -> ProjectStructureSchema:
        return ProjectStructureSchema(
            tree=[self._tree_to_schema(node) for node in analysis.tree],
            important_files=[
                ImportantFileSchema(
                    path=item.path,
                    file_name=item.file_name,
                    role=item.role,
                    explanation=item.explanation,
                )
                for item in analysis.important_files
            ],
            modules=[
                StructureModuleSchema(
                    name=item.name,
                    module_type=item.module_type,
                    description=item.description,
                    related_files=item.related_files,
                    paths=item.paths,
                )
                for item in analysis.modules
            ],
            student_explanation=analysis.student_explanation,
        )

    def _tree_to_schema(self, node: TreeNodeData) -> StructureTreeNodeSchema:
        return StructureTreeNodeSchema(
            path=node.path,
            name=node.name,
            type=node.type,
            role=node.role,
            explanation=node.explanation,
            children=[self._tree_to_schema(child) for child in node.children],
        )
