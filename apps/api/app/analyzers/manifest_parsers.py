"""Manifest file parsing helpers for tech stack detection."""

from __future__ import annotations

import json
import re
from pathlib import PurePosixPath

_MANIFEST_NAMES: frozenset[str] = frozenset(
    {
        "package.json",
        "package-lock.json",
        "yarn.lock",
        "pnpm-lock.yaml",
        "requirements.txt",
        "pyproject.toml",
        "pipfile",
        "dockerfile",
        "docker-compose.yml",
        "docker-compose.yaml",
        "schema.prisma",
        "prisma.schema",
        "appsettings.json",
        ".env.example",
        "readme.md",
        "pom.xml",
        "build.gradle",
        "build.gradle.kts",
    }
)


def normalize_path(path: str) -> str:
    return PurePosixPath(path.replace("\\", "/")).as_posix()


def basename(path: str) -> str:
    return PurePosixPath(normalize_path(path)).name.lower()


def is_manifest_file(path: str) -> bool:
    name = basename(path)
    if name in _MANIFEST_NAMES:
        return True
    if name.endswith(".csproj") or name.endswith(".sln"):
        return True
    norm = normalize_path(path).lower()
    return "/migrations/" in norm or norm.endswith(".sql")


def index_files_by_basename(paths: list[str]) -> dict[str, list[str]]:
    index: dict[str, list[str]] = {}
    for path in paths:
        key = basename(path)
        index.setdefault(key, []).append(normalize_path(path))
    return index


def parse_json(content: str) -> dict | list | None:
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        return None


def parse_package_json(content: str) -> dict:
    data = parse_json(content)
    if not isinstance(data, dict):
        return {"dependencies": {}, "devDependencies": {}}

    deps: dict[str, str] = {}
    for key in ("dependencies", "devDependencies", "peerDependencies"):
        section = data.get(key)
        if isinstance(section, dict):
            deps.update({str(k).lower(): str(v) for k, v in section.items()})
    return {
        "name": data.get("name"),
        "dependencies": deps,
        "raw": data,
    }


def parse_requirements_txt(content: str) -> list[str]:
    packages: list[str] = []
    for line in content.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or line.startswith("-"):
            continue
        token = re.split(r"[>=<~!;\[]", line, maxsplit=1)[0].strip().lower()
        if token:
            packages.append(token.replace("_", "-"))
    return packages


def parse_pyproject_toml(content: str) -> list[str]:
    """Lightweight dependency extraction without requiring tomllib for all fields."""
    packages: list[str] = []
    in_deps = False
    for line in content.splitlines():
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            in_deps = stripped.lower() in {
                "[project.dependencies]",
                "[tool.poetry.dependencies]",
            }
            continue
        if in_deps and "=" in stripped and not stripped.startswith("#"):
            name = stripped.split("=", 1)[0].strip().strip('"').lower()
            if name and name not in {"python"}:
                packages.append(name)
    return packages


def collect_dependencies_from_lock(path: str, content: str) -> list[str]:
    name = basename(path)
    if name == "package-lock.json":
        data = parse_json(content)
        if isinstance(data, dict) and isinstance(data.get("packages"), dict):
            return [
                pkg.replace("node_modules/", "")
                for pkg in data["packages"]
                if pkg and not pkg.startswith("node_modules/")
            ]
    if name == "yarn.lock":
        return re.findall(r"^\"?(@?[\\w.-]+/@?[\\w.-]+)@?", content, re.MULTILINE)
    return []


def file_contains_any(text: str, needles: list[str]) -> list[str]:
    lowered = text.lower()
    return [needle for needle in needles if needle.lower() in lowered]
