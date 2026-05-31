"""Unit tests for GitHub repository URL parsing."""

from __future__ import annotations

import pytest

from app.core.exceptions import InvalidGitHubUrlError
from app.parsers.github_url import GitHubRepository, parse_github_repo_url


class TestParseGitHubRepoUrl:
    def test_standard_https_url(self):
        repo = parse_github_repo_url("https://github.com/octocat/Hello-World")
        assert repo == GitHubRepository(owner="octocat", repo="Hello-World")
        assert repo.normalized_url == "https://github.com/octocat/Hello-World"
        assert repo.archive_url == "https://github.com/octocat/Hello-World/archive/HEAD.zip"

    def test_trailing_slash(self):
        repo = parse_github_repo_url("https://github.com/user/repo/")
        assert repo.owner == "user"
        assert repo.repo == "repo"

    def test_git_suffix(self):
        repo = parse_github_repo_url("https://github.com/user/repo.git")
        assert repo.repo == "repo"

    def test_tree_path_uses_repo_root(self):
        repo = parse_github_repo_url("https://github.com/user/repo/tree/main/src")
        assert repo.owner == "user"
        assert repo.repo == "repo"

    def test_rejects_empty_url(self):
        with pytest.raises(InvalidGitHubUrlError) as exc:
            parse_github_repo_url("   ")
        assert exc.value.code == "INVALID_GITHUB_URL"

    def test_rejects_missing_scheme(self):
        with pytest.raises(InvalidGitHubUrlError):
            parse_github_repo_url("github.com/user/repo")

    def test_rejects_non_github_host(self):
        with pytest.raises(InvalidGitHubUrlError):
            parse_github_repo_url("https://gitlab.com/user/repo")

    def test_rejects_owner_only(self):
        with pytest.raises(InvalidGitHubUrlError):
            parse_github_repo_url("https://github.com/user")

    def test_rejects_invalid_owner(self):
        with pytest.raises(InvalidGitHubUrlError):
            parse_github_repo_url("https://github.com/-bad/repo")

    @pytest.mark.parametrize(
        "url",
        [
            "https://github.com/user/repo",
            "http://github.com/user/repo",
            "https://www.github.com/user/repo",
        ],
    )
    def test_accepts_common_public_url_forms(self, url: str):
        repo = parse_github_repo_url(url)
        assert repo.owner == "user"
        assert repo.repo == "repo"
