"""GitHub repository download — archive-based import with token-ready design."""

from __future__ import annotations

import hashlib
import io
from dataclasses import dataclass

import httpx

from app.core.config import settings
from app.core.exceptions import (
    GitHubImportFailedError,
    GitHubRepositoryNotFoundError,
    GitHubRepositoryTooLargeError,
)
from app.core.logging import get_logger
from app.parsers.github_url import GitHubRepository, parse_github_repo_url

logger = get_logger(__name__)


@dataclass
class GitImportResult:
    repository: GitHubRepository
    source_url: str
    archive_bytes: bytes
    checksum: str
    file_size_bytes: int
    original_file_name: str


class GitImportService:
    """
    Downloads public GitHub repositories via the archive API.

    Token support is optional — pass ``token`` for future private-repo imports.
    Never executes repository scripts; only downloads a static ZIP archive.
    """

    def __init__(
        self,
        *,
        token: str | None = None,
        timeout_seconds: float | None = None,
        max_bytes: int | None = None,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        self._token = token or settings.github_token
        self._timeout = timeout_seconds or settings.github_import_timeout_seconds
        self._max_bytes = max_bytes or settings.max_github_repo_bytes
        self._http_client = http_client

    def parse_repository_url(self, repo_url: str) -> GitHubRepository:
        return parse_github_repo_url(repo_url)

    async def download_repository(self, repo_url: str) -> GitImportResult:
        repository = self.parse_repository_url(repo_url)
        archive_url = repository.archive_url

        logger.info(
            "github_import_started",
            owner=repository.owner,
            repo=repository.repo,
            archive_url=archive_url,
        )

        try:
            archive_bytes = await self._fetch_archive(archive_url)
        except httpx.TimeoutException as exc:
            raise GitHubImportFailedError("GitHub download timed out") from exc
        except httpx.HTTPError as exc:
            raise GitHubImportFailedError(f"GitHub download failed: {exc}") from exc

        checksum = hashlib.sha256(archive_bytes).hexdigest()
        return GitImportResult(
            repository=repository,
            source_url=repository.normalized_url,
            archive_bytes=archive_bytes,
            checksum=checksum,
            file_size_bytes=len(archive_bytes),
            original_file_name=f"github-{repository.slug}.zip",
        )

    async def save_archive_to_storage(
        self,
        result: GitImportResult,
        *,
        project_id,
        upload_id,
        storage,
    ) -> str:
        buffer = io.BytesIO(result.archive_bytes)
        return storage.save_upload(
            project_id,
            upload_id,
            buffer,
            filename=result.original_file_name,
        )

    def _auth_headers(self) -> dict[str, str]:
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": settings.github_user_agent,
        }
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"
        return headers

    async def _fetch_archive(self, archive_url: str) -> bytes:
        if self._http_client is not None:
            return await self._read_response(self._http_client, archive_url)

        async with httpx.AsyncClient(
            timeout=httpx.Timeout(self._timeout),
            follow_redirects=True,
        ) as client:
            return await self._read_response(client, archive_url)

    async def _read_response(self, client: httpx.AsyncClient, url: str) -> bytes:
        async with client.stream("GET", url, headers=self._auth_headers()) as response:
            if response.status_code == 404:
                raise GitHubRepositoryNotFoundError("GitHub repository not found or is private")
            if response.status_code >= 400:
                raise GitHubImportFailedError(
                    f"GitHub returned HTTP {response.status_code} while downloading archive",
                )

            content_length = response.headers.get("content-length")
            if content_length is not None:
                try:
                    declared = int(content_length)
                except ValueError:
                    declared = None
                else:
                    if declared > self._max_bytes:
                        raise GitHubRepositoryTooLargeError(
                            f"Repository archive exceeds maximum size of "
                            f"{settings.max_github_repo_size_mb} MB",
                        )

            chunks: list[bytes] = []
            total = 0
            async for chunk in response.aiter_bytes(1024 * 1024):
                total += len(chunk)
                if total > self._max_bytes:
                    raise GitHubRepositoryTooLargeError(
                        f"Repository archive exceeds maximum size of "
                        f"{settings.max_github_repo_size_mb} MB",
                    )
                chunks.append(chunk)

        archive_bytes = b"".join(chunks)
        if not archive_bytes:
            raise GitHubImportFailedError("Downloaded repository archive is empty")

        return archive_bytes
