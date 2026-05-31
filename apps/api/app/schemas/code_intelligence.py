"""Code intelligence Pydantic schemas."""

from __future__ import annotations

from pydantic import Field

from app.schemas.common import SchemaBase
from app.schemas.project_entities import (
    ProjectApiEndpointRead,
    ProjectDatabaseEntityRead,
    ProjectRelationshipRead,
)


class DetectedSymbolSchema(SchemaBase):
    name: str
    kind: str
    line: int | None = None
    confidence_score: float = Field(ge=0.0, le=1.0)


class ApiRouteDetectionSchema(SchemaBase):
    method: str
    path: str
    handler_name: str | None = None
    confidence_score: float = Field(ge=0.0, le=1.0)


class DbEntityDetectionSchema(SchemaBase):
    name: str
    entity_type: str
    confidence_score: float = Field(ge=0.0, le=1.0)
    fields: list[str] = Field(default_factory=list)


class ExternalCallSchema(SchemaBase):
    target: str
    call_type: str
    confidence_score: float = Field(ge=0.0, le=1.0)


class FileIntelligenceSchema(SchemaBase):
    file_path: str
    language: str | None = None
    detected_symbols: list[DetectedSymbolSchema] = Field(default_factory=list)
    imports: list[str] = Field(default_factory=list)
    exports: list[str] = Field(default_factory=list)
    api_routes: list[ApiRouteDetectionSchema] = Field(default_factory=list)
    db_entities: list[DbEntityDetectionSchema] = Field(default_factory=list)
    external_calls: list[ExternalCallSchema] = Field(default_factory=list)
    auth_related: bool = False
    ai_related: bool = False


class RelationshipDetectionSchema(SchemaBase):
    source_type: str
    source_name: str
    source_file: str
    relation_type: str
    target_type: str
    target_name: str
    target_file: str | None = None
    confidence_score: float = Field(ge=0.0, le=1.0)


class CodeIntelligencePayloadSchema(SchemaBase):
    files: list[FileIntelligenceSchema] = Field(default_factory=list)
    api_endpoints: list[ApiRouteDetectionSchema] = Field(default_factory=list)
    db_entities: list[DbEntityDetectionSchema] = Field(default_factory=list)
    relationships: list[RelationshipDetectionSchema] = Field(default_factory=list)
    summary: str = ""


class CodeIntelligenceResponse(SchemaBase):
    project_id: str
    intelligence: CodeIntelligencePayloadSchema
    persisted_api_endpoints: list[ProjectApiEndpointRead] = Field(default_factory=list)
    persisted_db_entities: list[ProjectDatabaseEntityRead] = Field(default_factory=list)
    persisted_relationships: list[ProjectRelationshipRead] = Field(default_factory=list)
