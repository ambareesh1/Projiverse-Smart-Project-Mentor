"""Project folder and file structure analysis with student-friendly explanations."""

from __future__ import annotations

from dataclasses import dataclass, field

from app.analyzers.structure_rules import (
    FOLDER_EXPLANATIONS,
    MODULE_DEFINITIONS,
    ROOT_IMPORTANT_FILES,
)
from app.analyzers.structure_tree import TreeNodeData, build_tree_from_paths
from app.core.logging import get_logger
from app.models.enums import ModuleType

logger = get_logger(__name__)


@dataclass
class ProjectFileInput:
    path: str
    file_name: str
    file_role: str | None = None


@dataclass
class ImportantFileData:
    path: str
    file_name: str
    role: str
    explanation: str


@dataclass
class ModuleData:
    name: str
    module_type: ModuleType
    description: str
    related_files: list[str] = field(default_factory=list)
    paths: list[str] = field(default_factory=list)


@dataclass
class StructureAnalysisResult:
    tree: list[TreeNodeData]
    important_files: list[ImportantFileData]
    modules: list[ModuleData]
    student_explanation: str


class ProjectStructureAnalyzerService:
    """Analyzes project structure using rule-based folder and file explanations."""

    def analyze(self, files: list[ProjectFileInput]) -> StructureAnalysisResult:
        paths = [file.path.replace("\\", "/") for file in files]
        role_by_path = self._collect_roles(paths)

        tree = build_tree_from_paths(
            paths,
            annotate_directory=lambda node: self._annotate_directory(node),
        )
        important_files = self._detect_important_files(files)
        modules = self._detect_modules(paths, role_by_path)
        student_explanation = self._build_student_explanation(modules, important_files, tree)

        logger.info(
            "structure_analyzed",
            file_count=len(files),
            modules=len(modules),
            important_files=len(important_files),
        )

        return StructureAnalysisResult(
            tree=tree,
            important_files=important_files,
            modules=modules,
            student_explanation=student_explanation,
        )

    def _annotate_directory(self, node: TreeNodeData) -> None:
        rule = FOLDER_EXPLANATIONS.get(node.name.lower())
        if rule:
            node.role = rule["role"]
            node.explanation = rule["explanation"]

    def _collect_roles(self, paths: list[str]) -> dict[str, str]:
        roles: dict[str, str] = {}
        for path in paths:
            parts = path.split("/")
            built: list[str] = []
            for part in parts[:-1]:
                built.append(part)
                folder_path = "/".join(built)
                rule = FOLDER_EXPLANATIONS.get(part.lower())
                if rule:
                    roles[folder_path] = rule["role"]
            file_name = parts[-1].lower()
            root_rule = ROOT_IMPORTANT_FILES.get(file_name)
            if root_rule and len(parts) == 1:
                roles[path] = root_rule["role"]
        return roles

    def _detect_important_files(self, files: list[ProjectFileInput]) -> list[ImportantFileData]:
        important: list[ImportantFileData] = []
        for file in files:
            normalized = file.path.replace("\\", "/")
            name = file.file_name.lower()
            rule = ROOT_IMPORTANT_FILES.get(name)
            if rule is None and name == "readme.md":
                rule = ROOT_IMPORTANT_FILES["readme.md"]
            if rule is None:
                continue
            depth = normalized.count("/")
            if name in {"main.py", "program.cs"} and depth > 2:
                continue
            important.append(
                ImportantFileData(
                    path=normalized,
                    file_name=file.file_name,
                    role=rule["role"],
                    explanation=rule["explanation"],
                ),
            )
        return sorted(important, key=lambda item: item.path.lower())

    def _detect_modules(
        self,
        paths: list[str],
        role_by_path: dict[str, str],
    ) -> list[ModuleData]:
        modules: list[ModuleData] = []

        for definition in MODULE_DEFINITIONS:
            allowed_roles = {role.strip() for role in definition["roles"].split(",")}
            related_files: list[str] = []
            module_paths: list[str] = []

            for path in paths:
                normalized = path.replace("\\", "/")
                path_role = self._path_role(normalized, role_by_path)
                if path_role in allowed_roles:
                    related_files.append(normalized)
                    continue
                for folder_path, folder_role in role_by_path.items():
                    if folder_role in allowed_roles and normalized.startswith(f"{folder_path}/"):
                        related_files.append(normalized)
                        if folder_path not in module_paths:
                            module_paths.append(folder_path)
                        break

            if not related_files:
                continue

            modules.append(
                ModuleData(
                    name=definition["name"],
                    module_type=ModuleType(definition["module_type"]),
                    description=definition["description"],
                    related_files=sorted(set(related_files)),
                    paths=sorted(set(module_paths)),
                ),
            )

        return modules

    def _path_role(self, path: str, role_by_path: dict[str, str]) -> str | None:
        if path in role_by_path:
            return role_by_path[path]
        parts = path.split("/")
        for index in range(len(parts) - 1, 0, -1):
            prefix = "/".join(parts[:index])
            if prefix in role_by_path:
                return role_by_path[prefix]
        file_name = parts[-1].lower()
        root_rule = ROOT_IMPORTANT_FILES.get(file_name)
        return root_rule["role"] if root_rule else None

    def _build_student_explanation(
        self,
        modules: list[ModuleData],
        important_files: list[ImportantFileData],
        tree: list[TreeNodeData],
    ) -> str:
        if not modules and not important_files:
            return (
                "This project structure could not be mapped to common frontend, backend, "
                "or database folders yet. Upload more source files or check the file tree."
            )

        module_names = [module.name.replace(" Module", "").lower() for module in modules]
        if len(module_names) == 1:
            opening = f"The project mainly looks like a {module_names[0]} project."
        elif len(module_names) == 2:
            opening = (
                f"The project is divided into {module_names[0]} and {module_names[1]} areas."
            )
        elif module_names:
            joined = ", ".join(module_names[:-1])
            opening = f"The project is divided into {joined}, and {module_names[-1]} areas."
        else:
            opening = "The project contains several important configuration and entry files."

        highlights: list[str] = []
        for node in self._walk_directories(tree):
            if node.explanation and node.role in {"frontend", "backend", "database", "ai"}:
                highlights.append(node.explanation)

        if important_files:
            highlights.append(important_files[0].explanation)

        detail = ""
        if highlights:
            detail = " " + " ".join(highlights[:3])

        return f"{opening}{detail}".strip()

    def _walk_directories(self, nodes: list[TreeNodeData]) -> list[TreeNodeData]:
        collected: list[TreeNodeData] = []
        for node in nodes:
            if node.type == "directory":
                collected.append(node)
                collected.extend(self._walk_directories(node.children))
        return collected
