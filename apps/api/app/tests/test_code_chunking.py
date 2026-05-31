"""Code chunking engine unit tests."""

from __future__ import annotations

import pytest

from app.analyzers.chunking.engine import FileChunkingEngine
from app.analyzers.chunking.types import FileChunkInput
from app.tests.fixtures.chunking_samples import (
    DOTNET_CONTROLLER,
    EXPRESS_ROUTES,
    PLAIN_TEXT_FALLBACK,
    PYTHON_FASTAPI,
    REACT_COMPONENT,
    SQL_SCHEMA,
)


@pytest.fixture
def engine() -> FileChunkingEngine:
    return FileChunkingEngine(
        max_chunk_chars=2000,
        min_chunk_chars=40,
        overlap_lines=2,
        max_file_size_for_chunking=1024 * 1024,
    )


def _chunk(
    engine: FileChunkingEngine,
    path: str,
    content: str,
    *,
    language: str | None = None,
    extension: str | None = None,
    file_role: str | None = None,
):
    return engine.chunk_file(
        FileChunkInput(
            file_path=path,
            language=language,
            extension=extension,
            file_role=file_role,
            content=content,
        ),
    )


def test_python_fastapi_chunks_by_function(engine):
    chunks = _chunk(
        engine,
        "backend/routes/items.py",
        PYTHON_FASTAPI,
        language="python",
        extension="py",
        file_role="backend",
    )

    assert len(chunks) >= 2
    names = {symbol for chunk in chunks for symbol in chunk.metadata.get("symbols", [])}
    assert "list_items" in names or "create_item" in names or "ItemService" in names
    assert all(chunk.start_line >= 1 for chunk in chunks)
    assert all(chunk.end_line >= chunk.start_line for chunk in chunks)
    assert all(len(chunk.chunk_text) <= 2000 for chunk in chunks)
    assert chunks[0].metadata["module_type"] == "backend"


def test_react_component_chunks(engine):
    chunks = _chunk(
        engine,
        "frontend/components/ItemList.tsx",
        REACT_COMPONENT,
        language="typescript",
        extension="tsx",
        file_role="frontend",
    )

    assert len(chunks) >= 1
    assert any("ItemList" in chunk.chunk_text for chunk in chunks)
    assert chunks[0].metadata["module_type"] == "frontend"


def test_express_route_chunks(engine):
    chunks = _chunk(
        engine,
        "backend/routes/users.js",
        EXPRESS_ROUTES,
        language="javascript",
        extension="js",
        file_role="backend",
    )

    assert len(chunks) >= 1
    assert any("/api/users" in chunk.chunk_text for chunk in chunks)


def test_dotnet_controller_chunks(engine):
    chunks = _chunk(
        engine,
        "backend/Controllers/ItemsController.cs",
        DOTNET_CONTROLLER,
        language="csharp",
        extension="cs",
        file_role="backend",
    )

    assert len(chunks) >= 1
    assert any("ItemsController" in chunk.chunk_text for chunk in chunks)


def test_sql_schema_chunks(engine):
    chunks = _chunk(
        engine,
        "db/schema.sql",
        SQL_SCHEMA,
        language="sql",
        extension="sql",
        file_role="database",
    )

    assert len(chunks) >= 1
    assert any("users" in chunk.chunk_text for chunk in chunks)
    assert chunks[0].metadata["module_type"] == "database"


def test_fallback_line_range_chunking(engine):
    chunks = _chunk(
        engine,
        "misc/notes.txt",
        PLAIN_TEXT_FALLBACK,
        language=None,
        extension="txt",
    )

    assert len(chunks) >= 1
    assert chunks[0].start_line == 1


def test_skips_binary_extension(engine):
    chunks = _chunk(
        engine,
        "assets/logo.png",
        "fake",
        extension="png",
    )
    assert chunks == []


def test_skips_ignored_path(engine):
    chunks = _chunk(
        engine,
        "node_modules/pkg/index.js",
        "console.log('x')",
        language="javascript",
        extension="js",
    )
    assert chunks == []


def test_skips_huge_file(engine):
    small_engine = FileChunkingEngine(max_file_size_for_chunking=100)
    chunks = _chunk(small_engine, "big.py", "x" * 200, language="python", extension="py")
    assert chunks == []


def test_chunk_metadata_fields(engine):
    chunks = _chunk(
        engine,
        "backend/routes/items.py",
        PYTHON_FASTAPI,
        language="python",
        extension="py",
        file_role="backend",
    )

    metadata = chunks[0].metadata
    assert metadata["language"] == "python"
    assert metadata["file_path"] == "backend/routes/items.py"
    assert metadata["file_role"] == "backend"
    assert "symbols" in metadata
    assert metadata["module_type"] == "backend"


def test_no_tiny_chunks(engine):
    chunks = _chunk(
        engine,
        "backend/routes/items.py",
        PYTHON_FASTAPI,
        language="python",
        extension="py",
    )
    for chunk in chunks:
        assert len(chunk.chunk_text.strip()) >= 20
