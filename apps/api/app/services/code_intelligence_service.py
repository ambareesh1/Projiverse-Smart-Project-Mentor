"""Code intelligence orchestration — analyze, persist entities, and serve."""

from __future__ import annotations

import uuid
from pathlib import Path

from sqlalchemy.orm import Session

from app.analyzers.code_intelligence.types import FileIntelligence
from app.analyzers.code_intelligence_analyzer_service import (
    CodeIntelligenceAnalyzerService,
    SourceFileInput,
)
from app.core.exceptions import ProjectNotFoundError
from app.core.logging import get_logger
from app.models.enums import EntityType, ExplanationSectionType, RelationType
from app.models.project_analysis import (
    ProjectApiEndpoint,
    ProjectDatabaseEntity,
    ProjectRelationship,
)
from app.repositories.project_child_repository import (
    ProjectApiEndpointRepository,
    ProjectDatabaseEntityRepository,
    ProjectExplanationRepository,
    ProjectFileRepository,
    ProjectRelationshipRepository,
    ProjectUploadRepository,
)
from app.repositories.project_repository import ProjectRepository
from app.schemas.code_intelligence import (
    ApiRouteDetectionSchema,
    CodeIntelligencePayloadSchema,
    CodeIntelligenceResponse,
    DbEntityDetectionSchema,
    DetectedSymbolSchema,
    ExternalCallSchema,
    FileIntelligenceSchema,
    RelationshipDetectionSchema,
)
from app.schemas.project_entities import (
    ProjectApiEndpointRead,
    ProjectDatabaseEntityRead,
    ProjectRelationshipRead,
)
from app.storage import get_storage

logger = get_logger(__name__)

_ENTITY_TYPE_MAP = {
    "table": EntityType.TABLE,
    "model": EntityType.MODEL,
    "collection": EntityType.COLLECTION,
    "schema": EntityType.SCHEMA,
}

_RELATION_TYPE_MAP = {
    "imports": RelationType.IMPORTS,
    "uses": RelationType.USES,
    "reads": RelationType.READS,
    "writes": RelationType.WRITES,
    "routes_to": RelationType.ROUTES_TO,
    "calls": RelationType.CALLS,
    "depends_on": RelationType.DEPENDS_ON,
}


class CodeIntelligenceService:
    """Runs static code intelligence and persists detected entities."""

    def __init__(
        self,
        db: Session,
        *,
        analyzer: CodeIntelligenceAnalyzerService | None = None,
    ) -> None:
        self.db = db
        self.analyzer = analyzer or CodeIntelligenceAnalyzerService()
        self.projects = ProjectRepository(db)
        self.files = ProjectFileRepository(db)
        self.uploads = ProjectUploadRepository(db)
        self.api_endpoints = ProjectApiEndpointRepository(db)
        self.db_entities = ProjectDatabaseEntityRepository(db)
        self.relationships = ProjectRelationshipRepository(db)
        self.explanations = ProjectExplanationRepository(db)
        self.storage = get_storage()

    def get_code_intelligence(
        self,
        project_id: uuid.UUID,
        *,
        refresh: bool = False,
    ) -> CodeIntelligenceResponse:
        project = self.projects.get_by_id(project_id)
        if project is None:
            raise ProjectNotFoundError(str(project_id))

        if not refresh:
            cached = self._load_cached(project_id)
            if cached is not None:
                return self._build_response(project_id, cached, from_cache=True)

        analysis = self.analyze_and_persist(project_id)
        return self._build_response(project_id, analysis, from_cache=False)

    def analyze_and_persist(self, project_id: uuid.UUID) -> CodeIntelligencePayloadSchema:
        project = self.projects.get_by_id(project_id)
        if project is None:
            raise ProjectNotFoundError(str(project_id))

        sources = self._load_source_files(project_id)
        result = self.analyzer.analyze(sources)
        payload = self._to_payload(result.files, result)

        route_auth = {
            file.file_path: file.auth_related for file in result.files if file.auth_related
        }
        self._persist_entities(project_id, result, route_auth)
        self.explanations.upsert_section(
            project_id=project_id,
            section_type=ExplanationSectionType.CODE_FLOW,
            title="Code Intelligence",
            simple_explanation=result.summary,
            content_json=payload.model_dump(),
            display_order=3,
        )
        self.db.commit()
        logger.info("code_intelligence_persisted", project_id=str(project_id))
        return payload

    def _load_source_files(self, project_id: uuid.UUID) -> list[SourceFileInput]:
        records = self.files.list_all_by_project(project_id)
        root = self._latest_extraction_root(project_id)
        sources: list[SourceFileInput] = []

        for record in records:
            content = self._read_file_content(root, record.path)
            if content is None:
                continue
            sources.append(
                SourceFileInput(
                    path=record.path.replace("\\", "/"),
                    language=record.language,
                    extension=record.extension,
                    content=content,
                ),
            )
        return sources

    def _read_file_content(self, root: Path | None, relative_path: str) -> str | None:
        if root is None:
            return None
        file_path = root / Path(*relative_path.replace("\\", "/").split("/"))
        if not file_path.is_file():
            return None
        try:
            return file_path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            return None

    def _latest_extraction_root(self, project_id: uuid.UUID) -> Path | None:
        uploads = self.uploads.list_by_project(project_id)
        if not uploads:
            return None
        latest = max(uploads, key=lambda item: item.created_at)
        root = self.storage.extraction_dir(project_id, latest.id)
        return root if root.is_dir() else None

    def _persist_entities(self, project_id: uuid.UUID, result, route_auth: dict) -> None:
        endpoint_rows: list[ProjectApiEndpoint] = []
        seen_routes: set[tuple[str, str]] = set()
        for file_intel in result.files:
            for route in file_intel.api_routes:
                key = (route.method, route.path)
                if key in seen_routes:
                    continue
                seen_routes.add(key)
                endpoint_rows.append(
                    ProjectApiEndpoint(
                        project_id=project_id,
                        method=route.method,
                        path=route.path,
                        controller_file=file_intel.file_path,
                        handler_name=route.handler_name,
                        request_summary=(
                            f"Detected with confidence {route.confidence_score:.2f}"
                        ),
                        auth_required=route_auth.get(file_intel.file_path, False),
                    ),
                )

        entity_rows: list[ProjectDatabaseEntity] = []
        for file_intel in result.files:
            for entity in file_intel.db_entities:
                entity_rows.append(
                    ProjectDatabaseEntity(
                        project_id=project_id,
                        entity_name=entity.name,
                        entity_type=_ENTITY_TYPE_MAP.get(entity.entity_type, EntityType.MODEL),
                        source_file=file_intel.file_path,
                        fields={"columns": entity.fields} if entity.fields else None,
                    ),
                )

        relationship_rows: list[ProjectRelationship] = []
        for rel in result.relationships:
            relation_type = _RELATION_TYPE_MAP.get(rel.relation_type, RelationType.USES)
            relationship_rows.append(
                ProjectRelationship(
                    project_id=project_id,
                    source_type=rel.source_type,
                    source_name=rel.source_name,
                    source_file=rel.source_file,
                    relation_type=relation_type,
                    target_type=rel.target_type,
                    target_name=rel.target_name,
                    target_file=rel.target_file,
                    confidence_score=rel.confidence_score,
                ),
            )

        self.api_endpoints.replace_for_project(project_id, endpoint_rows)
        self.db_entities.replace_for_project(project_id, entity_rows)
        self.relationships.replace_for_project(project_id, relationship_rows)

    def _load_cached(self, project_id: uuid.UUID) -> CodeIntelligencePayloadSchema | None:
        explanation = self.explanations.get_by_section(
            project_id,
            ExplanationSectionType.CODE_FLOW,
        )
        if explanation is None or not explanation.content_json:
            return None
        payload = dict(explanation.content_json)
        payload["summary"] = explanation.simple_explanation
        return CodeIntelligencePayloadSchema.model_validate(payload)

    def _build_response(
        self,
        project_id: uuid.UUID,
        payload: CodeIntelligencePayloadSchema,
        *,
        from_cache: bool,
    ) -> CodeIntelligenceResponse:
        if from_cache:
            endpoints = self.api_endpoints.list_all_by_project(project_id)
            entities = self.db_entities.list_all_by_project(project_id)
            relationships = self.relationships.list_all_by_project(project_id)
        else:
            endpoints = self.api_endpoints.list_all_by_project(project_id)
            entities = self.db_entities.list_all_by_project(project_id)
            relationships = self.relationships.list_all_by_project(project_id)

        return CodeIntelligenceResponse(
            project_id=str(project_id),
            intelligence=payload,
            persisted_api_endpoints=[
                ProjectApiEndpointRead.model_validate(item) for item in endpoints
            ],
            persisted_db_entities=[
                ProjectDatabaseEntityRead.model_validate(item) for item in entities
            ],
            persisted_relationships=[
                ProjectRelationshipRead.model_validate(item) for item in relationships
            ],
        )

    def _to_payload(self, files: list[FileIntelligence], result) -> CodeIntelligencePayloadSchema:
        return CodeIntelligencePayloadSchema(
            files=[self._file_to_schema(file) for file in files],
            api_endpoints=[
                ApiRouteDetectionSchema.model_validate(route.__dict__)
                for route in result.api_endpoints
            ],
            db_entities=[
                DbEntityDetectionSchema.model_validate(entity.__dict__)
                for entity in result.db_entities
            ],
            relationships=[
                RelationshipDetectionSchema.model_validate(rel.__dict__)
                for rel in result.relationships
            ],
            summary=result.summary,
        )

    def _file_to_schema(self, file_intel: FileIntelligence) -> FileIntelligenceSchema:
        return FileIntelligenceSchema(
            file_path=file_intel.file_path,
            language=file_intel.language,
            detected_symbols=[
                DetectedSymbolSchema.model_validate(symbol.__dict__)
                for symbol in file_intel.detected_symbols
            ],
            imports=file_intel.imports,
            exports=file_intel.exports,
            api_routes=[
                ApiRouteDetectionSchema.model_validate(route.__dict__)
                for route in file_intel.api_routes
            ],
            db_entities=[
                DbEntityDetectionSchema.model_validate(entity.__dict__)
                for entity in file_intel.db_entities
            ],
            external_calls=[
                ExternalCallSchema.model_validate(call.__dict__)
                for call in file_intel.external_calls
            ],
            auth_related=file_intel.auth_related,
            ai_related=file_intel.ai_related,
        )
