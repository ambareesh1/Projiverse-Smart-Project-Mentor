"""Viva preparation read models."""

from __future__ import annotations

import uuid
from typing import Literal

from pydantic import BaseModel, Field

VivaCategory = Literal[
    "basic",
    "architecture",
    "code",
    "database",
    "api",
    "ai_ml",
    "deployment",
    "follow_up",
]

VivaDifficulty = Literal["beginner", "intermediate", "advanced"]


class VivaQuestion(BaseModel):
    question_key: str
    category: VivaCategory
    order: int
    question: str
    suggested_answer: str = Field(
        ...,
        description="Short spoken answer — 2-4 sentences max.",
    )
    common_mistakes: str
    confidence_tip: str
    difficulty: VivaDifficulty
    follow_up_questions: list[str] = Field(default_factory=list)


class VivaPrepRead(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    title: str
    introduction: str
    categories: list[VivaCategory]
    questions: list[VivaQuestion]
    total_questions: int
