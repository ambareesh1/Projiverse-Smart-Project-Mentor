"""Resource mapper tests."""

from __future__ import annotations

from app.analyzers.glossary.resource_mapper import map_resource_url


def test_map_react_resource():
    url = map_resource_url("Component", category="frontend", framework_hint="React")
    assert url == "https://react.dev/learn"


def test_map_fastapi_resource():
    url = map_resource_url("Controller", category="backend", framework_hint="FastAPI")
    assert url == "https://fastapi.tiangolo.com/"


def test_map_postgresql_resource():
    url = map_resource_url("Database", category="database", framework_hint="PostgreSQL")
    assert "postgresql.org" in url


def test_map_internal_fallback():
    url = map_resource_url("UnknownTerm", category="general", framework_hint="")
    assert url.startswith("/learn/")
