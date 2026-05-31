"""TechStackDetectorService unit tests."""

from __future__ import annotations

from pathlib import Path

from app.analyzers.file_role_classifier import infer_file_role
from app.analyzers.tech_stack_detector_service import (
    DetectionInput,
    ProjectFileRef,
    TechStackDetectorService,
)
from app.models.enums import FileRole
from app.tests.fixtures.tech_stack_manifests import (
    SAMPLE_DOCKER_COMPOSE,
    SAMPLE_DOCKERFILE,
    SAMPLE_ENV_EXAMPLE,
    SAMPLE_FASTAPI_REQUIREMENTS,
    SAMPLE_REACT_FASTAPI_PACKAGE_JSON,
)


def _build_full_stack_input(tmp_path: Path) -> DetectionInput:
    root = tmp_path / "project"
    root.mkdir()
    (root / "package.json").write_text(SAMPLE_REACT_FASTAPI_PACKAGE_JSON, encoding="utf-8")
    (root / "requirements.txt").write_text(SAMPLE_FASTAPI_REQUIREMENTS, encoding="utf-8")
    (root / ".env.example").write_text(SAMPLE_ENV_EXAMPLE, encoding="utf-8")
    (root / "docker-compose.yml").write_text(SAMPLE_DOCKER_COMPOSE, encoding="utf-8")
    (root / "Dockerfile").write_text(SAMPLE_DOCKERFILE, encoding="utf-8")
    (root / "src" / "components").mkdir(parents=True)
    (root / "src" / "components" / "App.tsx").write_text(
        "export default function App() {}",
        encoding="utf-8",
    )
    (root / "app").mkdir(parents=True, exist_ok=True)
    (root / "app" / "main.py").write_text("from fastapi import FastAPI", encoding="utf-8")

    files = [
        ProjectFileRef(path="package.json", file_name="package.json"),
        ProjectFileRef(path="requirements.txt", file_name="requirements.txt"),
        ProjectFileRef(path=".env.example", file_name=".env.example"),
        ProjectFileRef(path="docker-compose.yml", file_name="docker-compose.yml"),
        ProjectFileRef(path="Dockerfile", file_name="Dockerfile"),
        ProjectFileRef(path="src/components/App.tsx", file_name="App.tsx", language="typescript"),
        ProjectFileRef(path="app/main.py", file_name="main.py", language="python"),
    ]
    return DetectionInput(project_id="test-project", files=files, extraction_root=root)


def test_detects_react_fastapi_postgres_opencv_stack(tmp_path: Path):
    service = TechStackDetectorService()
    result = service.detect(_build_full_stack_input(tmp_path))

    assert result.frontend.framework == "React"
    assert result.frontend.language == "TypeScript"
    assert "package.json dependency 'react'" in result.frontend.evidence[0]

    assert result.backend.framework == "FastAPI"
    assert result.backend.language == "Python"
    assert any("fastapi" in item for item in result.backend.evidence)

    assert result.database.type == "PostgreSQL"
    assert result.ai_ml.detected is True
    assert "OpenCV" in result.ai_ml.libraries
    assert result.auth.detected is True
    assert result.auth.type == "JWT"
    assert result.devops.docker is True
    assert "pip" in result.package_managers
    assert result.confidence_score > 0.5
    assert "React" in result.natural_language_summary
    assert "FastAPI" in result.natural_language_summary
    assert "PostgreSQL" in result.natural_language_summary
    assert "OpenCV" in result.natural_language_summary


def test_does_not_guess_without_evidence():
    service = TechStackDetectorService()
    result = service.detect(
        DetectionInput(
            project_id="empty",
            files=[ProjectFileRef(path="README.md", file_name="README.md")],
            file_contents={"README.md": "# Empty project"},
        ),
    )

    assert result.frontend.framework == "None"
    assert result.backend.framework == "None"
    assert result.database.type == "Unknown"
    assert result.ai_ml.detected is False
    assert result.confidence_score == 0.0


def test_detects_nextjs_from_dependency():
    service = TechStackDetectorService()
    package_json = '{"dependencies": {"next": "14.0.0", "react": "18.2.0"}}'
    result = service.detect(
        DetectionInput(
            project_id="next",
            files=[ProjectFileRef(path="package.json", file_name="package.json")],
            file_contents={"package.json": package_json},
        ),
    )

    assert result.frontend.framework == "Next.js"
    assert any("next" in item for item in result.frontend.evidence)


def test_file_role_classifier_uses_detected_stack(tmp_path: Path):
    service = TechStackDetectorService()
    summary = service.detect(_build_full_stack_input(tmp_path))

    assert infer_file_role("package.json", summary) == FileRole.FRONTEND
    assert infer_file_role("requirements.txt", summary) == FileRole.BACKEND
    assert infer_file_role("docker-compose.yml", summary) == FileRole.DEVOPS
    assert infer_file_role("src/components/App.tsx", summary) == FileRole.FRONTEND
    assert infer_file_role("app/main.py", summary) == FileRole.BACKEND
