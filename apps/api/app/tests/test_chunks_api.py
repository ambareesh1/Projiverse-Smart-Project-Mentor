"""Code chunks API route tests."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_code_chunking_service
from app.main import app
from app.schemas.chunks import CodeChunksResponse, CodeChunksSummarySchema
from app.schemas.project_entities import ProjectCodeChunkRead

PROJECT_ID = uuid.UUID("22222222-2222-4222-8222-222222222222")
FILE_ID = uuid.UUID("33333333-3333-4333-8333-333333333333")
CHUNK_ID = uuid.UUID("44444444-4444-4444-8444-444444444444")


@pytest.fixture
def mock_chunking_service():
    return MagicMock()


@pytest.fixture
def client_with_chunks_mock(mock_chunking_service):
    app.dependency_overrides[get_code_chunking_service] = lambda: mock_chunking_service
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_get_chunks_endpoint(client_with_chunks_mock, mock_chunking_service):
    mock_chunking_service.get_chunks.return_value = CodeChunksResponse(
        project_id=str(PROJECT_ID),
        chunks=[
            ProjectCodeChunkRead(
                id=CHUNK_ID,
                created_at=datetime.now(UTC),
                project_id=PROJECT_ID,
                file_id=FILE_ID,
                chunk_index=0,
                chunk_text="def list_items():\n    return []",
                summary=None,
                start_line=5,
                end_line=8,
                embedding_id=None,
                chunk_metadata={
                    "language": "python",
                    "file_path": "backend/routes/items.py",
                    "file_role": "backend",
                    "symbols": ["list_items"],
                    "module_type": "backend",
                },
            ),
        ],
        summary=CodeChunksSummarySchema(
            total_files=3,
            chunkable_files=1,
            skipped_files=2,
            total_chunks=1,
        ),
        from_cache=False,
    )

    response = client_with_chunks_mock.get(f"/api/v1/projects/{PROJECT_ID}/chunks")

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["summary"]["total_chunks"] == 1
    assert body["data"]["chunks"][0]["chunk_metadata"]["symbols"] == ["list_items"]
    mock_chunking_service.get_chunks.assert_called_once_with(PROJECT_ID, refresh=False)


def test_get_chunks_refresh(client_with_chunks_mock, mock_chunking_service):
    mock_chunking_service.get_chunks.return_value = CodeChunksResponse(
        project_id=str(PROJECT_ID),
        chunks=[],
        summary=CodeChunksSummarySchema(),
        from_cache=False,
    )

    response = client_with_chunks_mock.get(
        f"/api/v1/projects/{PROJECT_ID}/chunks",
        params={"refresh": "true"},
    )

    assert response.status_code == 200
    mock_chunking_service.get_chunks.assert_called_once_with(PROJECT_ID, refresh=True)
