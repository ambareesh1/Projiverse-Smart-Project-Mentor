"""Tech stack detection Pydantic schemas."""

from __future__ import annotations

from pydantic import Field

from app.schemas.common import SchemaBase


class StackLayerSchema(SchemaBase):
    framework: str | None = None
    language: str | None = None
    evidence: list[str] = Field(default_factory=list)


class FrontendStackSchema(SchemaBase):
    framework: str = "Unknown"
    language: str = "Unknown"
    evidence: list[str] = Field(default_factory=list)


class BackendStackSchema(SchemaBase):
    framework: str = "Unknown"
    language: str = "Unknown"
    evidence: list[str] = Field(default_factory=list)


class DatabaseStackSchema(SchemaBase):
    type: str = "Unknown"
    evidence: list[str] = Field(default_factory=list)


class AiMlStackSchema(SchemaBase):
    detected: bool = False
    libraries: list[str] = Field(default_factory=list)
    evidence: list[str] = Field(default_factory=list)


class DevOpsStackSchema(SchemaBase):
    docker: bool = False
    kubernetes: bool = False
    ci_cd: list[str] = Field(default_factory=list)
    evidence: list[str] = Field(default_factory=list)


class AuthStackSchema(SchemaBase):
    detected: bool = False
    type: str = "Unknown"
    evidence: list[str] = Field(default_factory=list)


class TechStackSummarySchema(SchemaBase):
    frontend: FrontendStackSchema = Field(default_factory=FrontendStackSchema)
    backend: BackendStackSchema = Field(default_factory=BackendStackSchema)
    database: DatabaseStackSchema = Field(default_factory=DatabaseStackSchema)
    ai_ml: AiMlStackSchema = Field(default_factory=AiMlStackSchema)
    devops: DevOpsStackSchema = Field(default_factory=DevOpsStackSchema)
    auth: AuthStackSchema = Field(default_factory=AuthStackSchema)
    package_managers: list[str] = Field(default_factory=list)
    confidence_score: float = Field(default=0.0, ge=0.0, le=1.0)
    natural_language_summary: str = ""


class TechStackResponse(SchemaBase):
    project_id: str
    tech_stack_summary: TechStackSummarySchema
