"""Learning roadmap API schemas."""

from __future__ import annotations

from uuid import UUID

from pydantic import Field

from app.schemas.common import SchemaBase, UUIDReadMixin


class LearningRoadmapStep(SchemaBase):
    step_key: str = Field(description="Stable identifier for progress tracking")
    order: int = Field(ge=1)
    concept_title: str
    simple_explanation: str
    why_it_matters: str
    project_usage: str
    difficulty: str = Field(description="beginner | intermediate | advanced")
    resource_url: str
    resource_label: str = "Learn more"


class LearningRoadmapRead(UUIDReadMixin, SchemaBase):
    project_id: UUID
    title: str
    introduction: str
    steps: list[LearningRoadmapStep]
    total_steps: int
