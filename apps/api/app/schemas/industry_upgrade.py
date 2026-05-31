"""Industry upgrade advisor read models."""

from __future__ import annotations

import uuid
from typing import Literal

from pydantic import BaseModel, Field

MaturityLevel = Literal[
    "basic_college_project",
    "good_academic_project",
    "industry_ready_foundation",
    "production_ready",
]

ImprovementArea = Literal[
    "validation",
    "error_handling",
    "authentication",
    "authorization",
    "logging",
    "testing",
    "docker",
    "ci_cd",
    "database_indexing",
    "security",
    "monitoring",
    "caching",
    "api_documentation",
]

ImprovementUiGroup = Literal[
    "priority",
    "security",
    "scalability",
    "code_quality",
    "deployment",
]

ImprovementPriority = Literal["high", "medium", "optional"]
ImprovementDifficulty = Literal["beginner_friendly", "advanced"]


class IndustryImprovement(BaseModel):
    improvement_key: str
    area: ImprovementArea
    ui_group: ImprovementUiGroup
    title: str
    why_it_matters: str
    how_to_add: str
    difficulty: ImprovementDifficulty
    priority: ImprovementPriority
    example_file_location: str
    already_present: bool = False


class IndustryUpgradeRead(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    title: str
    introduction: str
    maturity_level: MaturityLevel
    maturity_label: str
    maturity_score: int = Field(..., ge=0, le=100)
    encouragement: str
    present_areas: list[ImprovementArea]
    improvements: list[IndustryImprovement]
    total_improvements: int
    missing_count: int
