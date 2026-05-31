"""SQLAlchemy ORM models — import all entities for Alembic autogenerate."""

from app.models.project import Project
from app.models.project_analysis import (
    ProjectApiEndpoint,
    ProjectDatabaseEntity,
    ProjectDependency,
    ProjectModule,
    ProjectRelationship,
)
from app.models.project_content import (
    ProjectAudioAsset,
    ProjectDiagram,
    ProjectExplanation,
    ProjectGlossaryTerm,
    ProjectLearningResource,
)
from app.models.project_file import ProjectFile
from app.models.project_processing_job import ProjectProcessingJob
from app.models.project_question import ProjectCodeChunk, ProjectQuestion
from app.models.project_upload import ProjectUpload
from app.models.user import User

__all__ = [
    "User",
    "Project",
    "ProjectUpload",
    "ProjectProcessingJob",
    "ProjectFile",
    "ProjectModule",
    "ProjectDependency",
    "ProjectApiEndpoint",
    "ProjectDatabaseEntity",
    "ProjectRelationship",
    "ProjectExplanation",
    "ProjectDiagram",
    "ProjectGlossaryTerm",
    "ProjectLearningResource",
    "ProjectCodeChunk",
    "ProjectQuestion",
    "ProjectAudioAsset",
]
