"""Build nested tree structures from flat project file paths."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field


@dataclass
class TreeNodeData:
    path: str
    name: str
    type: str
    role: str | None = None
    explanation: str | None = None
    children: list[TreeNodeData] = field(default_factory=list)


def build_tree_from_paths(
    paths: list[str],
    *,
    annotate_directory: Callable[[TreeNodeData], None],
) -> list[TreeNodeData]:
    """Build a nested directory tree from slash-separated file paths."""
    roots: dict[str, dict] = {}

    for raw_path in sorted(set(paths)):
        parts = [part for part in raw_path.replace("\\", "/").split("/") if part]
        if not parts:
            continue

        level = roots
        built: list[str] = []

        for index, part in enumerate(parts):
            built.append(part)
            full_path = "/".join(built)
            is_file = index == len(parts) - 1

            if part not in level:
                node = TreeNodeData(
                    path=full_path,
                    name=part,
                    type="file" if is_file else "directory",
                )
                if not is_file:
                    annotate_directory(node)
                level[part] = {"node": node, "children": {}}

            entry = level[part]
            node = entry["node"]
            if is_file:
                node.type = "file"
            elif node.type != "directory":
                node.type = "directory"
                annotate_directory(node)

            if not is_file:
                level = entry["children"]

    return _flatten_tree(roots)


def _flatten_tree(level: dict[str, dict]) -> list[TreeNodeData]:
    nodes: list[TreeNodeData] = []
    for entry in level.values():
        node = entry["node"]
        node.children = _flatten_tree(entry["children"])
        nodes.append(node)
    return _sort_nodes(nodes)


def _sort_nodes(nodes: list[TreeNodeData]) -> list[TreeNodeData]:
    directories = sorted(
        [node for node in nodes if node.type == "directory"],
        key=lambda item: item.name.lower(),
    )
    files = sorted(
        [node for node in nodes if node.type == "file"],
        key=lambda item: item.name.lower(),
    )
    return directories + files
