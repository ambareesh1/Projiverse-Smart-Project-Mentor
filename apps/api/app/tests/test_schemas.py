"""Schema and repository tests."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from app.models.enums import ProjectSourceType, ProjectStatus, UserRole
from app.schemas.project import ProjectCreate, ProjectRead
from app.schemas.user import UserCreate, UserRead


def test_user_create_schema_validates_email():
    user = UserCreate(name="Ada", email="ada@example.com", role=UserRole.STUDENT)
    assert user.email == "ada@example.com"


def test_user_create_schema_rejects_invalid_email():
    with pytest.raises(ValidationError):
        UserCreate(name="Ada", email="not-an-email", role=UserRole.STUDENT)


def test_project_create_schema_defaults():
    project = ProjectCreate(
        owner_user_id=uuid.uuid4(),
        title="My App",
        source_type=ProjectSourceType.ZIP,
    )
    assert project.status == ProjectStatus.DRAFT


def test_user_read_from_dict():
    now = datetime.now(UTC)
    data = {
        "id": uuid.uuid4(),
        "name": "Test",
        "email": "test@example.com",
        "role": "student",
        "created_at": now,
        "updated_at": now,
    }
    user = UserRead.model_validate(data)
    assert user.role == UserRole.STUDENT


def test_project_read_from_dict():
    now = datetime.now(UTC)
    data = {
        "id": uuid.uuid4(),
        "owner_user_id": uuid.uuid4(),
        "title": "Demo",
        "description": None,
        "source_type": "github",
        "status": "completed",
        "tech_stack_summary": {"frontend": ["React"]},
        "created_at": now,
        "updated_at": now,
    }
    project = ProjectRead.model_validate(data)
    assert project.source_type == ProjectSourceType.GITHUB
