"""GitHub repository URL parsing and validation."""

from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import urlparse

from app.core.exceptions import InvalidGitHubUrlError

_GITHUB_HOSTS = frozenset({"github.com", "www.github.com"})
_OWNER_REPO_PATTERN = re.compile(r"^[a-zA-Z0-9](?:[a-zA-Z0-9._-]*[a-zA-Z0-9])?$")


@dataclass(frozen=True)
class GitHubRepository:
    owner: str
    repo: str

    @property
    def normalized_url(self) -> str:
        return f"https://github.com/{self.owner}/{self.repo}"

    @property
    def archive_url(self) -> str:
        """Default-branch archive download (no git binary required)."""
        return f"https://github.com/{self.owner}/{self.repo}/archive/HEAD.zip"

    @property
    def slug(self) -> str:
        return f"{self.owner}-{self.repo}"


def parse_github_repo_url(repo_url: str) -> GitHubRepository:
    """
    Parse and validate a public GitHub repository URL.

    Accepts:
      - https://github.com/owner/repo
      - https://github.com/owner/repo.git
      - https://github.com/owner/repo/tree/main
    """
    raw = repo_url.strip()
    if not raw:
        raise InvalidGitHubUrlError("Repository URL is required")

    if not raw.startswith(("http://", "https://")):
        raise InvalidGitHubUrlError("Repository URL must start with http:// or https://")

    parsed = urlparse(raw)
    host = parsed.netloc.lower()
    if host not in _GITHUB_HOSTS:
        raise InvalidGitHubUrlError("Only github.com repository URLs are supported")

    path = parsed.path.strip("/")
    if not path:
        raise InvalidGitHubUrlError("Repository URL must include owner and repository name")

    segments = [segment for segment in path.split("/") if segment]
    if len(segments) < 2:
        raise InvalidGitHubUrlError("Repository URL must include owner and repository name")

    owner, repo = segments[0], segments[1]
    if repo.endswith(".git"):
        repo = repo[:-4]

    _validate_segment(owner, "owner")
    _validate_segment(repo, "repository")

    return GitHubRepository(owner=owner, repo=repo)


def _validate_segment(value: str, label: str) -> None:
    if not value or not _OWNER_REPO_PATTERN.match(value):
        raise InvalidGitHubUrlError(f"Invalid GitHub {label}: {value!r}")
