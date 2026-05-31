"""Seed database with a test user and sample project."""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.models.enums import (
    DiagramType,
    ExplanationSectionType,
    JobStatus,
    JobType,
    ProjectSourceType,
    ProjectStatus,
    UserRole,
)
from app.models.project import Project
from app.models.project_content import ProjectDiagram, ProjectExplanation
from app.models.project_processing_job import ProjectProcessingJob
from app.models.user import User

# Fixed UUIDs for idempotent seeding in dev/test
SEED_USER_ID = uuid.UUID("11111111-1111-4111-8111-111111111111")
SEED_PROJECT_ID = uuid.UUID("22222222-2222-4222-8222-222222222222")


def seed(session: Session) -> None:
    """Insert sample data if not already present."""
    existing_user = session.get(User, SEED_USER_ID)
    if existing_user is None:
        user = User(
            id=SEED_USER_ID,
            name="Test Student",
            email="student@projiverse.dev",
            role=UserRole.STUDENT,
        )
        session.add(user)
    else:
        user = existing_user

    existing_project = session.get(Project, SEED_PROJECT_ID)
    if existing_project is None:
        project = Project(
            id=SEED_PROJECT_ID,
            owner_user_id=user.id,
            title="Sample Todo App",
            description="A demo project used for local development and integration tests.",
            source_type=ProjectSourceType.ZIP,
            status=ProjectStatus.COMPLETED,
            tech_stack_summary={
                "frontend": ["React", "TypeScript"],
                "backend": ["Node.js", "Express"],
                "database": ["PostgreSQL"],
            },
        )
        session.add(project)
        session.flush()

        session.add(
            ProjectProcessingJob(
                project_id=project.id,
                job_type=JobType.FULL_PIPELINE,
                status=JobStatus.COMPLETED,
                current_step="done",
                progress_percentage=100,
            )
        )
        session.add(
            ProjectExplanation(
                project_id=project.id,
                section_type=ExplanationSectionType.OVERVIEW,
                title="Project Overview",
                simple_explanation=(
                    "This is a todo application that lets users create, view, and delete tasks. "
                    "It has a React frontend and an Express backend connected to PostgreSQL."
                ),
                viva_explanation=(
                    "The project demonstrates CRUD operations, REST API design, and "
                    "client-server separation suitable for a mini project viva."
                ),
                industry_explanation=(
                    "Architecturally it follows a classic three-tier pattern. In production, "
                    "you would add authentication, input validation, migrations, and CI/CD."
                ),
                display_order=1,
            )
        )
        session.add(
            ProjectDiagram(
                project_id=project.id,
                diagram_type=DiagramType.ARCHITECTURE,
                title="High-Level Architecture",
                mermaid_code=(
                    "flowchart LR\n  UI[React UI] --> API[Express API]\n  API --> DB[(PostgreSQL)]"
                ),
                explanation="Shows how the frontend, backend, and database connect.",
            )
        )

    session.commit()


def main() -> None:
    from app.db.base import SessionLocal

    db = SessionLocal()
    try:
        seed(db)
        print("Seed data applied successfully.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
