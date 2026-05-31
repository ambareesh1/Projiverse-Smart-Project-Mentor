"""Integration tests for repositories — require PostgreSQL."""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.models.enums import ProjectSourceType, UserRole
from app.repositories.project_repository import ProjectRepository
from app.repositories.user_repository import UserRepository

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def db_session():
    engine = create_engine(settings.database_url)
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except OperationalError as exc:
        pytest.skip(f"PostgreSQL unavailable: {exc}")

    session_local = sessionmaker(bind=engine)
    session = session_local()
    yield session
    session.rollback()
    session.close()


def test_user_repository_crud(db_session):
    repo = UserRepository(db_session)
    email = f"repo-test-{uuid.uuid4().hex[:8]}@projiverse.dev"

    user = repo.create_user(name="Repo Test", email=email, role=UserRole.STUDENT)
    assert user.id is not None

    fetched = repo.get_by_email(email)
    assert fetched is not None
    assert fetched.name == "Repo Test"

    repo.update_user(fetched, name="Updated Name")
    db_session.commit()
    assert repo.get_by_id(user.id).name == "Updated Name"

    assert repo.delete_by_id(user.id)
    db_session.commit()
    assert repo.get_by_id(user.id) is None


def test_project_repository_list_by_owner(db_session):
    user_repo = UserRepository(db_session)
    project_repo = ProjectRepository(db_session)
    email = f"owner-{uuid.uuid4().hex[:8]}@projiverse.dev"

    user = user_repo.create_user(name="Owner", email=email)
    project = project_repo.create_project(
        owner_user_id=user.id,
        title="Integration Project",
        source_type=ProjectSourceType.GITHUB,
    )
    db_session.commit()

    projects = project_repo.list_by_owner(user.id)
    assert any(p.id == project.id for p in projects)

    project_repo.delete_by_id(project.id)
    user_repo.delete_by_id(user.id)
    db_session.commit()
