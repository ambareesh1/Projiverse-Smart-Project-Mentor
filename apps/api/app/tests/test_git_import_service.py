"""GitImportService download tests with mocked HTTP."""

from __future__ import annotations

import httpx
import pytest

from app.core.exceptions import (
    GitHubImportFailedError,
    GitHubRepositoryNotFoundError,
    GitHubRepositoryTooLargeError,
)
from app.services.git_import_service import GitImportService


@pytest.mark.asyncio
async def test_download_repository_success():
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"PK\x03\x04fake-zip")

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as client:
        service = GitImportService(http_client=client, max_bytes=1024 * 1024)
        result = await service.download_repository("https://github.com/user/repo")

    assert result.repository.slug == "user-repo"
    assert result.source_url == "https://github.com/user/repo"
    assert result.file_size_bytes == len(b"PK\x03\x04fake-zip")
    assert len(result.checksum) == 64


@pytest.mark.asyncio
async def test_download_repository_not_found():
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(404)

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as client:
        service = GitImportService(http_client=client)
        with pytest.raises(GitHubRepositoryNotFoundError) as exc:
            await service.download_repository("https://github.com/user/missing")
        assert exc.value.code == "REPOSITORY_NOT_FOUND"


@pytest.mark.asyncio
async def test_download_repository_too_large():
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"x" * 200)

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as client:
        service = GitImportService(http_client=client, max_bytes=100)
        with pytest.raises(GitHubRepositoryTooLargeError) as exc:
            await service.download_repository("https://github.com/user/repo")
        assert exc.value.code == "REPOSITORY_TOO_LARGE"


@pytest.mark.asyncio
async def test_download_empty_archive_fails():
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"")

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as client:
        service = GitImportService(http_client=client)
        with pytest.raises(GitHubImportFailedError) as exc:
            await service.download_repository("https://github.com/user/repo")
        assert exc.value.code == "IMPORT_FAILED"
