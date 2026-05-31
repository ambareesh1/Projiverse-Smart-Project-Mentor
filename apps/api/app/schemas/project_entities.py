"""Analysis and RAG entity Pydantic schemas."""

from typing import Any
from uuid import UUID

from pydantic import Field

from app.models.enums import (
    DependencyEcosystem,
    EntityType,
    ModuleType,
    RelationType,
)
from app.schemas.common import CreatedAtReadMixin, SchemaBase, UUIDReadMixin


class ProjectModuleCreate(SchemaBase):
    project_id: UUID
    name: str = Field(max_length=255)
    module_type: ModuleType
    description: str | None = None
    related_files: list[Any] | None = None


class ProjectModuleRead(UUIDReadMixin, CreatedAtReadMixin):
    project_id: UUID
    name: str
    module_type: ModuleType
    description: str | None
    related_files: list[Any] | None


class ProjectDependencyCreate(SchemaBase):
    project_id: UUID
    ecosystem: DependencyEcosystem
    name: str = Field(max_length=255)
    version: str | None = Field(default=None, max_length=128)
    purpose: str | None = None
    source_file: str | None = Field(default=None, max_length=2048)


class ProjectDependencyRead(UUIDReadMixin, CreatedAtReadMixin):
    project_id: UUID
    ecosystem: DependencyEcosystem
    name: str
    version: str | None
    purpose: str | None
    source_file: str | None


class ProjectApiEndpointCreate(SchemaBase):
    project_id: UUID
    method: str = Field(max_length=16)
    path: str = Field(max_length=2048)
    controller_file: str | None = Field(default=None, max_length=2048)
    handler_name: str | None = Field(default=None, max_length=255)
    request_summary: str | None = None
    response_summary: str | None = None
    auth_required: bool = False


class ProjectApiEndpointRead(UUIDReadMixin, CreatedAtReadMixin):
    project_id: UUID
    method: str
    path: str
    controller_file: str | None
    handler_name: str | None
    request_summary: str | None
    response_summary: str | None
    auth_required: bool


class ProjectDatabaseEntityCreate(SchemaBase):
    project_id: UUID
    entity_name: str = Field(max_length=255)
    entity_type: EntityType
    source_file: str | None = Field(default=None, max_length=2048)
    fields: dict[str, Any] | None = None
    relationships: dict[str, Any] | None = None


class ProjectDatabaseEntityRead(UUIDReadMixin, CreatedAtReadMixin):
    project_id: UUID
    entity_name: str
    entity_type: EntityType
    source_file: str | None
    fields: dict[str, Any] | None
    relationships: dict[str, Any] | None


class ProjectRelationshipCreate(SchemaBase):
    project_id: UUID
    source_type: str = Field(max_length=64)
    source_name: str = Field(max_length=512)
    relation_type: RelationType
    target_type: str = Field(max_length=64)
    target_name: str = Field(max_length=512)
    source_file: str | None = Field(default=None, max_length=2048)
    target_file: str | None = Field(default=None, max_length=2048)
    confidence_score: float = Field(default=1.0, ge=0.0, le=1.0)


class ProjectRelationshipRead(UUIDReadMixin, CreatedAtReadMixin):
    project_id: UUID
    source_type: str
    source_name: str
    source_file: str | None
    relation_type: RelationType
    target_type: str
    target_name: str
    target_file: str | None
    confidence_score: float


class ProjectCodeChunkCreate(SchemaBase):
    project_id: UUID
    file_id: UUID
    chunk_index: int = Field(ge=0)
    chunk_text: str
    summary: str | None = None
    start_line: int | None = Field(default=None, ge=1)
    end_line: int | None = Field(default=None, ge=1)
    embedding_id: str | None = Field(default=None, max_length=255)
    chunk_metadata: dict[str, Any] | None = None


class ProjectCodeChunkRead(UUIDReadMixin, CreatedAtReadMixin):
    project_id: UUID
    file_id: UUID
    chunk_index: int
    chunk_text: str
    summary: str | None
    start_line: int | None
    end_line: int | None
    embedding_id: str | None
    chunk_metadata: dict[str, Any] | None = None


class ProjectAudioAssetCreate(SchemaBase):
    project_id: UUID
    voice_provider: str = Field(max_length=64)
    voice_model: str = Field(max_length=128)
    script_text: str
    audio_url: str = Field(max_length=2048)
    language: str = Field(default="en", max_length=16)
    explanation_id: UUID | None = None
    duration_seconds: float | None = Field(default=None, ge=0)


class ProjectAudioAssetRead(UUIDReadMixin, CreatedAtReadMixin):
    project_id: UUID
    explanation_id: UUID | None
    voice_provider: str
    voice_model: str
    language: str
    script_text: str
    audio_url: str
    duration_seconds: float | None
