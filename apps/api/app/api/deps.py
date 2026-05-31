"""FastAPI dependencies — DB sessions, services, pagination."""

from collections.abc import Generator
from typing import Annotated

from fastapi import Depends, Query
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import SessionLocal
from app.services.code_chunking_service import CodeChunkingService
from app.services.code_intelligence_service import CodeIntelligenceService
from app.services.github_ingestion_service import GitHubIngestionService
from app.services.glossary_generator_service import GlossaryGeneratorService
from app.services.industry_upgrade_service import IndustryUpgradeService
from app.services.learning_roadmap_service import LearningRoadmapService
from app.services.viva_service import VivaPrepService
from app.services.project_diagram_generator_service import ProjectDiagramGeneratorService
from app.services.project_explanation_generator_service import (
    ProjectExplanationGeneratorService,
)
from app.services.project_processing_pipeline_service import ProjectProcessingPipelineService
from app.services.project_qa_service import ProjectQAService
from app.services.project_service import ProjectService
from app.services.structure_service import StructureService
from app.services.tech_stack_service import TechStackService
from app.services.admin_review_service import AdminReviewService
from app.services.upload_service import UploadService
from app.services.voice_explanation_service import VoiceExplanationService


def get_db() -> Generator[Session, None, None]:
    """Yield a SQLAlchemy session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_project_service(db: Session = Depends(get_db)) -> ProjectService:
    return ProjectService(db)


def get_admin_review_service(db: Session = Depends(get_db)) -> AdminReviewService:
    return AdminReviewService(db)


def get_upload_service(db: Session = Depends(get_db)) -> UploadService:
    return UploadService(db)


def get_github_ingestion_service(db: Session = Depends(get_db)) -> GitHubIngestionService:
    return GitHubIngestionService(db)


def get_tech_stack_service(db: Session = Depends(get_db)) -> TechStackService:
    return TechStackService(db)


def get_structure_service(db: Session = Depends(get_db)) -> StructureService:
    return StructureService(db)


def get_code_intelligence_service(db: Session = Depends(get_db)) -> CodeIntelligenceService:
    return CodeIntelligenceService(db)


def get_code_chunking_service(db: Session = Depends(get_db)) -> CodeChunkingService:
    return CodeChunkingService(db)


def get_explanation_generator_service(
    db: Session = Depends(get_db),
) -> ProjectExplanationGeneratorService:
    return ProjectExplanationGeneratorService(db)


def get_diagram_generator_service(
    db: Session = Depends(get_db),
) -> ProjectDiagramGeneratorService:
    return ProjectDiagramGeneratorService(db)


def get_glossary_generator_service(
    db: Session = Depends(get_db),
) -> GlossaryGeneratorService:
    return GlossaryGeneratorService(db)


def get_learning_roadmap_service(db: Session = Depends(get_db)) -> LearningRoadmapService:
    return LearningRoadmapService(db)


def get_viva_prep_service(db: Session = Depends(get_db)) -> VivaPrepService:
    return VivaPrepService(db)


def get_industry_upgrade_service(db: Session = Depends(get_db)) -> IndustryUpgradeService:
    return IndustryUpgradeService(db)


def get_pipeline_service(db: Session = Depends(get_db)) -> ProjectProcessingPipelineService:
    return ProjectProcessingPipelineService(db)


def get_project_qa_service(db: Session = Depends(get_db)) -> ProjectQAService:
    return ProjectQAService(db)


def get_voice_explanation_service(db: Session = Depends(get_db)) -> VoiceExplanationService:
    return VoiceExplanationService(db)


class PaginationParams:
    """Reusable pagination query parameters."""

    def __init__(
        self,
        page: int = Query(1, ge=1, description="Page number (1-based)"),
        page_size: int | None = Query(
            None,
            ge=1,
            le=settings.max_page_size,
            description="Items per page",
        ),
    ) -> None:
        self.page = page
        self.page_size = page_size or settings.default_page_size

    @property
    def skip(self) -> int:
        return (self.page - 1) * self.page_size


DbSession = Annotated[Session, Depends(get_db)]
ProjectServiceDep = Annotated[ProjectService, Depends(get_project_service)]
UploadServiceDep = Annotated[UploadService, Depends(get_upload_service)]
GitHubIngestionServiceDep = Annotated[GitHubIngestionService, Depends(get_github_ingestion_service)]
TechStackServiceDep = Annotated[TechStackService, Depends(get_tech_stack_service)]
StructureServiceDep = Annotated[StructureService, Depends(get_structure_service)]
CodeIntelligenceServiceDep = Annotated[
    CodeIntelligenceService,
    Depends(get_code_intelligence_service),
]
CodeChunkingServiceDep = Annotated[
    CodeChunkingService,
    Depends(get_code_chunking_service),
]
ExplanationGeneratorServiceDep = Annotated[
    ProjectExplanationGeneratorService,
    Depends(get_explanation_generator_service),
]
DiagramGeneratorServiceDep = Annotated[
    ProjectDiagramGeneratorService,
    Depends(get_diagram_generator_service),
]
GlossaryGeneratorServiceDep = Annotated[
    GlossaryGeneratorService,
    Depends(get_glossary_generator_service),
]
LearningRoadmapServiceDep = Annotated[
    LearningRoadmapService,
    Depends(get_learning_roadmap_service),
]
VivaPrepServiceDep = Annotated[VivaPrepService, Depends(get_viva_prep_service)]
IndustryUpgradeServiceDep = Annotated[
    IndustryUpgradeService,
    Depends(get_industry_upgrade_service),
]
PipelineServiceDep = Annotated[
    ProjectProcessingPipelineService,
    Depends(get_pipeline_service),
]
ProjectQAServiceDep = Annotated[ProjectQAService, Depends(get_project_qa_service)]
VoiceExplanationServiceDep = Annotated[
    VoiceExplanationService,
    Depends(get_voice_explanation_service),
]
AdminReviewServiceDep = Annotated[AdminReviewService, Depends(get_admin_review_service)]
PaginationDep = Annotated[PaginationParams, Depends()]
