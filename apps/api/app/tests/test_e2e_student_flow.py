"""End-to-end student journey tests for React + FastAPI + PostgreSQL ZIP upload."""

from __future__ import annotations

import io
import uuid
import zipfile
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.core.exceptions import LLMProviderError, UploadValidationError, ZipCorruptedError
from app.analyzers.project_structure_analyzer_service import (
    ProjectFileInput,
    ProjectStructureAnalyzerService,
)
from app.analyzers.tech_stack_detector_service import (
    DetectionInput,
    ProjectFileRef,
    TechStackDetectorService,
)
from app.api.deps import (
    get_explanation_generator_service,
    get_pipeline_service,
    get_project_qa_service,
    get_project_service,
    get_upload_service,
)
from app.main import app
from app.models.enums import (
    ExplanationSectionType,
    JobStatus,
    ProjectSourceType,
    ProjectStatus,
    ScanStatus,
)
from app.schemas.pipeline import ProcessProjectResponse
from app.schemas.project import ProjectExplanationRead, ProjectRead, ProjectStatusRead
from app.schemas.qa import AskQuestionResponse, RelatedFileRef
from app.services.code_extraction_service import CodeExtractionService
from app.services.file_inventory_service import FileInventoryService
from app.services.project_processing_pipeline_service import ProjectProcessingPipelineService
from app.services.upload_service import UploadService, ZipUploadResult
from app.tests.fixtures.sample_react_fastapi_project import (
    E2E_USER_ID,
    EXPECTED_ASK_KEYWORDS,
    EXPECTED_ASK_QUESTION,
    EXPECTED_LEARN_SECTIONS,
    EXPECTED_TECH_STACK,
    FRONTEND_ONLY_FILES,
    FULL_STACK_FILES,
    build_project_zip,
    project_file_refs,
    write_project_tree,
)

PROJECT_ID = uuid.UUID("22222222-2222-4222-8222-222222222222")
UPLOAD_ID = uuid.UUID("33333333-3333-4333-8333-333333333333")
JOB_ID = uuid.UUID("55555555-5555-4555-8555-555555555555")
USER_ID = uuid.UUID(E2E_USER_ID)
NOW = datetime.now(UTC)


@pytest.fixture
def sample_project_dir(tmp_path: Path) -> Path:
    root = tmp_path / "shop-demo"
    return write_project_tree(root)


@pytest.fixture
def sample_project_zip() -> bytes:
    return build_project_zip()


@pytest.fixture
def frontend_only_zip() -> bytes:
    return build_project_zip(FRONTEND_ONLY_FILES)


class TestSampleProjectAnalysis:
    def test_zip_contains_full_stack_layout(self, sample_project_zip: bytes):
        with zipfile.ZipFile(io.BytesIO(sample_project_zip)) as archive:
            names = set(archive.namelist())
        assert "frontend/src/App.tsx" in names
        assert "backend/app/main.py" in names
        assert "database/migrations/001_init.sql" in names

    def test_safe_zip_extraction(self, sample_project_zip: bytes, tmp_path: Path):
        zip_path = tmp_path / "shop.zip"
        zip_path.write_bytes(sample_project_zip)
        extract_root = tmp_path / "extracted"

        service = CodeExtractionService(max_file_bytes=1024 * 1024)
        result = service.extract(zip_path, extract_root)

        assert result.extracted_files_count >= 8
        assert (extract_root / "frontend/src/App.tsx").is_file()
        assert (extract_root / "backend/app/main.py").is_file()

    def test_file_inventory(self, sample_project_dir: Path):
        service = FileInventoryService(max_file_bytes=1024 * 1024)
        records = service.inventory_directory(sample_project_dir)

        paths = {record.relative_path.replace("\\", "/") for record in records}
        assert "frontend/src/App.tsx" in paths
        assert "backend/app/routes/items.py" in paths
        assert any(record.language == "python" for record in records)
        assert any(record.language == "typescript" for record in records)

    def test_detects_react_fastapi_postgresql(self, sample_project_dir: Path):
        files = [
            ProjectFileRef(path=path, file_name=name)
            for path, name in project_file_refs()
        ]
        service = TechStackDetectorService()
        result = service.detect(
            DetectionInput(
                project_id="e2e-sample",
                files=files,
                extraction_root=sample_project_dir,
            ),
        )

        assert result.frontend.framework == EXPECTED_TECH_STACK["frontend_framework"]
        assert result.backend.framework == EXPECTED_TECH_STACK["backend_framework"]
        assert result.database.type == EXPECTED_TECH_STACK["database_type"]
        assert "React" in result.natural_language_summary
        assert "FastAPI" in result.natural_language_summary

    def test_detects_frontend_backend_modules(self):
        file_inputs = [
            ProjectFileInput(path=path, file_name=name)
            for path, name in project_file_refs()
        ]
        analyzer = ProjectStructureAnalyzerService()
        result = analyzer.analyze(file_inputs)

        module_types = {module.module_type.value for module in result.modules}
        assert "frontend" in module_types
        assert "backend" in module_types

    def test_frontend_only_project_has_no_backend_framework(self, tmp_path: Path):
        root = tmp_path / "frontend-only"
        write_project_tree(root, FRONTEND_ONLY_FILES)
        files = [
            ProjectFileRef(path=path, file_name=name)
            for path, name in project_file_refs(FRONTEND_ONLY_FILES)
        ]
        result = TechStackDetectorService().detect(
            DetectionInput(project_id="frontend-only", files=files, extraction_root=root),
        )

        assert result.frontend.framework == "React"
        assert result.backend.framework in {"None", "Unknown"}
        assert result.database.type == "Unknown"


def _completed_project() -> ProjectRead:
    return ProjectRead(
        id=PROJECT_ID,
        owner_user_id=USER_ID,
        title="Shop Mentor Demo",
        description="React + FastAPI + PostgreSQL",
        source_type=ProjectSourceType.ZIP,
        status=ProjectStatus.COMPLETED,
        tech_stack_summary={
            "frontend": {"framework": "React"},
            "backend": {"framework": "FastAPI"},
            "database": {"type": "PostgreSQL"},
        },
        created_at=NOW,
        updated_at=NOW,
    )


def _explanation_rows() -> list[ProjectExplanationRead]:
    rows: list[ProjectExplanationRead] = []
    for index, section in enumerate(EXPECTED_LEARN_SECTIONS, start=1):
        rows.append(
            ProjectExplanationRead(
                id=uuid.uuid4(),
                project_id=PROJECT_ID,
                section_type=ExplanationSectionType(section),
                title=section.replace("_", " ").title(),
                simple_explanation=f"Explanation for {section}.",
                viva_explanation="Viva tip." if section == "viva" else None,
                industry_explanation=None,
                content_json={"section_type": section},
                display_order=index,
                created_at=NOW,
                updated_at=NOW,
            ),
        )
    return rows


@pytest.fixture
def e2e_client():
    project_service = MagicMock()
    upload_service = MagicMock()
    pipeline_service = MagicMock()
    explanation_service = MagicMock()
    qa_service = MagicMock()

    app.dependency_overrides[get_project_service] = lambda: project_service
    app.dependency_overrides[get_upload_service] = lambda: upload_service
    app.dependency_overrides[get_pipeline_service] = lambda: pipeline_service
    app.dependency_overrides[get_explanation_generator_service] = lambda: explanation_service
    app.dependency_overrides[get_project_qa_service] = lambda: qa_service

    client = TestClient(app)
    yield client, project_service, upload_service, pipeline_service, explanation_service, qa_service
    app.dependency_overrides.clear()


class TestStudentApiJourney:
    def test_happy_path_endpoint_sequence(self, e2e_client, sample_project_zip: bytes):
        client, projects, uploads, pipeline, explanations, qa = e2e_client

        projects.create_project.return_value = _completed_project().model_copy(
            update={"status": ProjectStatus.DRAFT},
        )
        create_resp = client.post(
            "/api/v1/projects",
            json={
                "owner_user_id": str(USER_ID),
                "title": "Shop Mentor Demo",
                "source_type": "zip",
            },
        )
        assert create_resp.status_code == 201
        project_id = create_resp.json()["data"]["id"]

        uploads.upload_zip = AsyncMock(
            return_value=ZipUploadResult(
                project_id=PROJECT_ID,
                upload_id=UPLOAD_ID,
                total_files_detected=len(FULL_STACK_FILES),
                ignored_files_count=0,
                scan_status=ScanStatus.CLEAN,
            ),
        )
        upload_resp = client.post(
            f"/api/v1/projects/{project_id}/upload/zip",
            files={"file": ("shop-demo.zip", sample_project_zip, "application/zip")},
        )
        assert upload_resp.status_code == 201
        assert upload_resp.json()["data"]["total_files_detected"] >= 8

        pipeline.start_processing.return_value = ProcessProjectResponse(
            project_id=project_id,
            job_id=str(JOB_ID),
            status=JobStatus.COMPLETED,
            message="Project processing completed",
            progress_percentage=100,
            current_step="completed",
        )
        process_resp = client.post(f"/api/v1/projects/{project_id}/process")
        assert process_resp.status_code == 202

        pipeline.get_status.return_value = ProjectStatusRead(
            project_id=PROJECT_ID,
            status=ProjectStatus.COMPLETED,
            latest_job=None,
        )
        status_resp = client.get(f"/api/v1/projects/{project_id}/status")
        assert status_resp.status_code == 200
        assert status_resp.json()["data"]["status"] == "completed"

        explanation_rows = _explanation_rows()
        explanations.list_explanations.return_value = (explanation_rows, len(explanation_rows))
        learn_resp = client.get(f"/api/v1/projects/{project_id}/explanations?page_size=50")
        assert learn_resp.status_code == 200
        section_types = {row["section_type"] for row in learn_resp.json()["data"]["items"]}
        for expected in EXPECTED_LEARN_SECTIONS:
            assert expected in section_types

        qa.ask_question.return_value = AskQuestionResponse(
            question_id=uuid.uuid4(),
            answer=(
                "The React frontend in frontend/src/App.tsx uses fetch() to call "
                "GET /api/v1/items on the FastAPI backend."
            ),
            simple_summary="Frontend fetch calls backend REST API.",
            related_files=[
                RelatedFileRef(
                    path="frontend/src/App.tsx",
                    role="frontend",
                    language="typescript",
                    relevance="fetch call",
                ),
                RelatedFileRef(
                    path="backend/app/routes/items.py",
                    role="backend",
                    language="python",
                    relevance="list_items route",
                ),
            ],
            related_terms=["REST API", "fetch"],
            suggested_followup_questions=["What JSON does the API return?"],
            answer_level="beginner",
        )
        ask_resp = client.post(
            f"/api/v1/projects/{project_id}/ask",
            json={"question": EXPECTED_ASK_QUESTION, "answer_level": "beginner"},
        )
        assert ask_resp.status_code == 200
        answer = ask_resp.json()["data"]["answer"].lower()
        assert any(keyword in answer for keyword in EXPECTED_ASK_KEYWORDS)
        assert len(ask_resp.json()["data"]["related_files"]) >= 1


def _build_pipeline_service() -> ProjectProcessingPipelineService:
    db = MagicMock()
    return ProjectProcessingPipelineService(
        db,
        tech_stack=MagicMock(),
        structure=MagicMock(),
        code_intelligence=MagicMock(),
        chunking=MagicMock(),
        explanations=MagicMock(),
        diagrams=MagicMock(),
        glossary=MagicMock(),
        learning_roadmap=MagicMock(),
        viva_prep=MagicMock(),
        industry_upgrade=MagicMock(),
    )


class TestPipelineGenerationSteps:
    def test_execute_pipeline_runs_all_student_outputs(self):
        service = _build_pipeline_service()
        project = MagicMock()
        project.id = PROJECT_ID
        job = MagicMock()
        job.id = JOB_ID
        job.project_id = PROJECT_ID

        service.projects = MagicMock()
        service.jobs = MagicMock()
        service.uploads = MagicMock()
        service.files = MagicMock()
        service.projects.get_by_id.return_value = project
        service.jobs.get_by_id.return_value = job
        service.uploads.list_by_project.return_value = [MagicMock()]
        service.files.list_all_by_project.return_value = [MagicMock()]

        service.execute_pipeline(PROJECT_ID, JOB_ID)

        service.tech_stack.detect_and_persist.assert_called_once()
        service.structure.analyze_and_persist.assert_called_once()
        service.code_intelligence.analyze_and_persist.assert_called_once()
        service.chunking.chunk_and_persist.assert_called_once()
        service.explanations.run_generation.assert_called_once()
        service.learning_roadmap.generate_and_persist.assert_called_once()
        service.viva_prep.generate_and_persist.assert_called_once()
        service.industry_upgrade.generate_and_persist.assert_called_once()
        service.diagrams.generate_and_persist.assert_called_once()
        service.glossary.generate_and_persist.assert_called_once()


class TestE2EFailureCases:
    def test_invalid_zip_extension_rejected(self, e2e_client):
        client, _, uploads, _, _, _ = e2e_client
        uploads.upload_zip = AsyncMock(
            side_effect=UploadValidationError("Only .zip files are accepted"),
        )

        response = client.post(
            f"/api/v1/projects/{PROJECT_ID}/upload/zip",
            files={"file": ("project.tar.gz", b"data", "application/gzip")},
        )

        assert response.status_code == 400
        assert response.json()["error"]["code"] == "UPLOAD_VALIDATION_ERROR"

    def test_corrupted_zip_rejected_on_extraction(self, tmp_path: Path):
        zip_path = tmp_path / "bad.zip"
        zip_path.write_bytes(b"not-a-valid-zip")
        service = CodeExtractionService(max_file_bytes=1024 * 1024)

        with pytest.raises(ZipCorruptedError):
            service.extract(zip_path, tmp_path / "out")

    @pytest.mark.asyncio
    async def test_huge_upload_rejected(self):
        service = UploadService(MagicMock())
        big = b"PK\x03\x04" + b"x" * (2 * 1024 * 1024)

        class FakeUpload:
            filename = "big.zip"
            content_type = "application/zip"

            async def read(self, size: int) -> bytes:
                return big

        with patch("app.services.upload_service.settings") as mock_settings:
            mock_settings.max_upload_bytes = 1024
            mock_settings.max_upload_size_mb = 1
            with pytest.raises(UploadValidationError, match="maximum upload size"):
                await service._read_and_validate_upload(FakeUpload())  # type: ignore[arg-type]

    def test_ai_provider_failure_returns_502_on_ask(self, e2e_client):
        client, _, _, _, _, qa = e2e_client
        qa.ask_question.side_effect = LLMProviderError("upstream timeout")

        response = client.post(
            f"/api/v1/projects/{PROJECT_ID}/ask",
            json={"question": EXPECTED_ASK_QUESTION},
        )

        assert response.status_code == 502
        assert response.json()["error"]["code"] == "LLM_PROVIDER_ERROR"

    def test_pipeline_marks_failed_when_explanations_fail(self):
        service = _build_pipeline_service()
        project = MagicMock()
        job = MagicMock()
        job.project_id = PROJECT_ID
        service.projects = MagicMock()
        service.jobs = MagicMock()
        service.uploads = MagicMock()
        service.files = MagicMock()
        service.projects.get_by_id.return_value = project
        service.jobs.get_by_id.return_value = job
        service.uploads.list_by_project.return_value = [MagicMock()]
        service.files.list_all_by_project.return_value = [MagicMock()]
        service.explanations.run_generation.side_effect = LLMProviderError("model unavailable")

        with patch.object(service, "_mark_failed") as mark_failed:
            service.execute_pipeline(PROJECT_ID, JOB_ID)

        mark_failed.assert_called_once()
        exc = mark_failed.call_args[0][2]
        assert isinstance(exc, LLMProviderError)


class TestExplanationSectionTypes:
    def test_viva_section_in_expected_learn_set(self):
        assert ExplanationSectionType.VIVA.value in EXPECTED_LEARN_SECTIONS
