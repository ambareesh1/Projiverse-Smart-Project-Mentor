"""Repository layer — data access only, no business logic."""

from app.repositories.base import BaseRepository
from app.repositories.project_child_repository import (
    ProjectApiEndpointRepository,
    ProjectAudioAssetRepository,
    ProjectCodeChunkRepository,
    ProjectDatabaseEntityRepository,
    ProjectDependencyRepository,
    ProjectDiagramRepository,
    ProjectExplanationRepository,
    ProjectFileRepository,
    ProjectGlossaryTermRepository,
    ProjectLearningResourceRepository,
    ProjectModuleRepository,
    ProjectProcessingJobRepository,
    ProjectQuestionRepository,
    ProjectRelationshipRepository,
    ProjectUploadRepository,
)
from app.repositories.project_repository import ProjectRepository
from app.repositories.user_repository import UserRepository

__all__ = [
    "BaseRepository",
    "UserRepository",
    "ProjectRepository",
    "ProjectUploadRepository",
    "ProjectProcessingJobRepository",
    "ProjectFileRepository",
    "ProjectModuleRepository",
    "ProjectDependencyRepository",
    "ProjectApiEndpointRepository",
    "ProjectDatabaseEntityRepository",
    "ProjectRelationshipRepository",
    "ProjectExplanationRepository",
    "ProjectDiagramRepository",
    "ProjectGlossaryTermRepository",
    "ProjectLearningResourceRepository",
    "ProjectCodeChunkRepository",
    "ProjectQuestionRepository",
    "ProjectAudioAssetRepository",
]
