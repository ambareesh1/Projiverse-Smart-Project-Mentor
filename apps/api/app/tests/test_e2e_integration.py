"""Full-stack E2E tests against PostgreSQL — require a running database.

Run:
  docker compose up -d postgres redis
  cd apps/api && alembic upgrade head
  pytest app/tests/test_e2e_integration.py -m integration -v

Or: make test-integration
"""

from __future__ import annotations

import time
import uuid

import pytest
from sqlalchemy.orm import Session

from app.models.enums import ProjectStatus
from app.repositories.project_repository import ProjectRepository
from app.tests.fixtures.sample_react_fastapi_project import (
    E2E_USER_ID,
    EXPECTED_ASK_KEYWORDS,
    EXPECTED_ASK_QUESTION,
    EXPECTED_LEARN_SECTIONS,
    build_project_zip,
)

pytestmark = pytest.mark.integration

POLL_INTERVAL_SECONDS = 2
PIPELINE_TIMEOUT_SECONDS = 180


def _wait_for_pipeline(client, project_id: uuid.UUID) -> dict:
    deadline = time.monotonic() + PIPELINE_TIMEOUT_SECONDS
    last_status: dict | None = None

    while time.monotonic() < deadline:
        response = client.get(f"/api/v1/projects/{project_id}/status")
        assert response.status_code == 200, response.text
        last_status = response.json()["data"]
        status = last_status["status"]

        if status == ProjectStatus.COMPLETED.value:
            return last_status
        if status == ProjectStatus.FAILED.value:
            job = last_status.get("latest_job") or {}
            pytest.fail(
                f"Pipeline failed: step={job.get('current_step')} "
                f"error={job.get('error_message')}",
            )

        time.sleep(POLL_INTERVAL_SECONDS)

    pytest.fail(f"Pipeline timed out after {PIPELINE_TIMEOUT_SECONDS}s; last={last_status}")


def _create_project(client) -> uuid.UUID:
    response = client.post(
        "/api/v1/projects",
        json={
            "owner_user_id": E2E_USER_ID,
            "title": f"Integration E2E {uuid.uuid4().hex[:8]}",
            "source_type": "zip",
        },
    )
    assert response.status_code == 201, response.text
    return uuid.UUID(response.json()["data"]["id"])


@pytest.fixture(autouse=True)
def _cleanup_integration_projects(integration_db: Session, integration_client):
    """Remove projects created during integration tests."""
    created_ids: list[uuid.UUID] = []
    original_post = integration_client.post

    def tracking_post(url, *args, **kwargs):
        response = original_post(url, *args, **kwargs)
        if url == "/api/v1/projects" and response.status_code == 201:
            created_ids.append(uuid.UUID(response.json()["data"]["id"]))
        return response

    integration_client.post = tracking_post  # type: ignore[method-assign]
    yield
    integration_client.post = original_post  # type: ignore[method-assign]

    repo = ProjectRepository(integration_db)
    for project_id in created_ids:
        repo.delete_by_id(project_id)
    integration_db.commit()


class TestStudentFlowIntegration:
    def test_full_journey_create_upload_process_learn_ask(
        self,
        integration_client,
        integration_user,
    ):
        client = integration_client
        project_id = _create_project(client)

        zip_bytes = build_project_zip()
        upload_resp = client.post(
            f"/api/v1/projects/{project_id}/upload/zip",
            files={"file": ("shop-demo.zip", zip_bytes, "application/zip")},
        )
        assert upload_resp.status_code == 201, upload_resp.text
        assert upload_resp.json()["data"]["total_files_detected"] >= 8

        process_resp = client.post(f"/api/v1/projects/{project_id}/process")
        assert process_resp.status_code == 202, process_resp.text

        status = _wait_for_pipeline(client, project_id)
        assert status["status"] == "completed"

        learn_resp = client.get(f"/api/v1/projects/{project_id}/explanations?page_size=50")
        assert learn_resp.status_code == 200
        section_types = {row["section_type"] for row in learn_resp.json()["data"]["items"]}
        for expected in EXPECTED_LEARN_SECTIONS:
            assert expected in section_types

        ask_resp = client.post(
            f"/api/v1/projects/{project_id}/ask",
            json={"question": EXPECTED_ASK_QUESTION, "answer_level": "beginner"},
        )
        assert ask_resp.status_code == 200, ask_resp.text
        answer = ask_resp.json()["data"]["answer"].lower()
        assert any(keyword in answer for keyword in EXPECTED_ASK_KEYWORDS)
        assert len(ask_resp.json()["data"]["related_files"]) >= 1

    def test_invalid_zip_extension_rejected(self, integration_client, integration_user):
        project_id = _create_project(integration_client)

        response = integration_client.post(
            f"/api/v1/projects/{project_id}/upload/zip",
            files={"file": ("readme.txt", b"hello", "text/plain")},
        )

        assert response.status_code == 400
        assert response.json()["error"]["code"] == "UPLOAD_VALIDATION_ERROR"

    def test_corrupted_zip_rejected(self, integration_client, integration_user):
        project_id = _create_project(integration_client)

        response = integration_client.post(
            f"/api/v1/projects/{project_id}/upload/zip",
            files={"file": ("bad.zip", b"not-a-valid-zip", "application/zip")},
        )

        assert response.status_code == 400
        assert response.json()["error"]["code"] in {"ZIP_CORRUPTED", "UPLOAD_VALIDATION_ERROR"}
