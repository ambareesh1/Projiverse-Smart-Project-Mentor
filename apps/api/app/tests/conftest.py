"""Pytest fixtures — test client, db session overrides, integration helpers."""

from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings
from app.main import app
from app.models.enums import UserRole
from app.models.user import User
from app.tests.fixtures.sample_react_fastapi_project import E2E_USER_ID


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture(scope="session")
def postgres_available() -> None:
    """Skip integration tests when PostgreSQL is not reachable."""
    engine = create_engine(
        settings.database_url,
        connect_args={"connect_timeout": 3},
    )
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except OperationalError as exc:
        pytest.skip(f"PostgreSQL unavailable: {exc}")
    finally:
        engine.dispose()


@pytest.fixture
def integration_db(postgres_available: None) -> Session:
    """Real SQLAlchemy session against PostgreSQL (rolls back after each test)."""
    engine = create_engine(
        settings.database_url,
        connect_args={"connect_timeout": 3},
    )
    session = sessionmaker(bind=engine)()
    try:
        yield session
    finally:
        session.rollback()
        session.close()
        engine.dispose()


@pytest.fixture
def integration_user(integration_db: Session) -> User:
    """Ensure the demo E2E student user exists."""
    user_id = uuid.UUID(E2E_USER_ID)
    user = integration_db.get(User, user_id)
    if user is None:
        user = User(
            id=user_id,
            name="E2E Student",
            email="e2e-student@projiverse.dev",
            role=UserRole.STUDENT,
        )
        integration_db.add(user)
        integration_db.commit()
        integration_db.refresh(user)
    return user


@pytest.fixture
def integration_client(integration_user: User, tmp_path, monkeypatch):
    """
    TestClient wired to real PostgreSQL with AI mock mode and isolated storage.
    """
    monkeypatch.setattr(settings, "ai_mock_mode", True)
    monkeypatch.setattr(settings, "voice_mock_mode", True)
    monkeypatch.setattr(settings, "storage_root", str(tmp_path / "storage"))

    with TestClient(app) as client:
        yield client
