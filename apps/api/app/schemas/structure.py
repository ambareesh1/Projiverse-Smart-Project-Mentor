"""Project structure analysis response schemas."""

from __future__ import annotations

from pydantic import Field

from app.models.enums import ModuleType
from app.schemas.common import SchemaBase
from app.schemas.project_entities import ProjectModuleRead


class StructureTreeNodeSchema(SchemaBase):
    path: str
    name: str
    type: str
    role: str | None = None
    explanation: str | None = None
    children: list[StructureTreeNodeSchema] = Field(default_factory=list)


class ImportantFileSchema(SchemaBase):
    path: str
    file_name: str
    role: str
    explanation: str


class StructureModuleSchema(SchemaBase):
    name: str
    module_type: ModuleType
    description: str
    related_files: list[str] = Field(default_factory=list)
    paths: list[str] = Field(default_factory=list)


class ProjectStructureSchema(SchemaBase):
    tree: list[StructureTreeNodeSchema] = Field(default_factory=list)
    important_files: list[ImportantFileSchema] = Field(default_factory=list)
    modules: list[StructureModuleSchema] = Field(default_factory=list)
    student_explanation: str = ""


class ProjectStructureResponse(SchemaBase):
    project_id: str
    structure: ProjectStructureSchema
    persisted_modules: list[ProjectModuleRead] = Field(default_factory=list)
