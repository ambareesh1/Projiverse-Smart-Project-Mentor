"""ProjectStructureAnalyzerService unit tests."""

from __future__ import annotations

from app.analyzers.project_structure_analyzer_service import (
    ProjectFileInput,
    ProjectStructureAnalyzerService,
)
from app.models.enums import ModuleType


def _sample_files() -> list[ProjectFileInput]:
    return [
        ProjectFileInput(path="README.md", file_name="README.md"),
        ProjectFileInput(path="package.json", file_name="package.json"),
        ProjectFileInput(path="docker-compose.yml", file_name="docker-compose.yml"),
        ProjectFileInput(path="frontend/src/components/App.tsx", file_name="App.tsx"),
        ProjectFileInput(path="frontend/src/pages/Home.tsx", file_name="Home.tsx"),
        ProjectFileInput(path="frontend/src/hooks/useAuth.ts", file_name="useAuth.ts"),
        ProjectFileInput(path="backend/app/main.py", file_name="main.py"),
        ProjectFileInput(path="backend/app/routes/users.py", file_name="users.py"),
        ProjectFileInput(path="backend/app/services/user_service.py", file_name="user_service.py"),
        ProjectFileInput(path="backend/requirements.txt", file_name="requirements.txt"),
        ProjectFileInput(path="database/migrations/001_init.sql", file_name="001_init.sql"),
    ]


def test_builds_tree_with_folder_explanations():
    service = ProjectStructureAnalyzerService()
    result = service.analyze(_sample_files())

    frontend_node = _find_node(result.tree, "frontend")
    components_node = _find_node(result.tree, "components")
    routes_node = _find_node(result.tree, "routes")

    assert frontend_node is not None
    assert frontend_node.type == "directory"
    assert frontend_node.role == "frontend"
    assert components_node is not None
    assert "reusable UI pieces" in (components_node.explanation or "")
    assert routes_node is not None
    assert "API URLs" in (routes_node.explanation or "")


def test_detects_important_root_files():
    service = ProjectStructureAnalyzerService()
    result = service.analyze(_sample_files())

    names = {item.file_name for item in result.important_files}
    assert "README.md" in names
    assert "package.json" in names
    assert "docker-compose.yml" in names
    assert "requirements.txt" in names


def test_creates_project_modules():
    service = ProjectStructureAnalyzerService()
    result = service.analyze(_sample_files())

    module_types = {module.module_type for module in result.modules}
    assert ModuleType.FRONTEND in module_types
    assert ModuleType.BACKEND in module_types
    assert ModuleType.DATABASE in module_types
    assert ModuleType.DEVOPS in module_types

    frontend = next(m for m in result.modules if m.module_type == ModuleType.FRONTEND)
    assert "frontend/src/components/App.tsx" in frontend.related_files


def test_student_explanation_is_simple_and_informative():
    service = ProjectStructureAnalyzerService()
    result = service.analyze(_sample_files())

    assert "divided into" in result.student_explanation.lower()
    assert len(result.student_explanation) > 40


def test_empty_project_returns_helpful_message():
    service = ProjectStructureAnalyzerService()
    result = service.analyze([])

    assert result.tree == []
    assert result.modules == []
    assert "could not be mapped" in result.student_explanation.lower()


def _find_node(nodes, name: str):
    for node in nodes:
        if node.name == name:
            return node
        found = _find_node(node.children, name)
        if found is not None:
            return found
    return None
