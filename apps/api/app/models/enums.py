"""Domain enumerations — mirrored in PostgreSQL via SQLAlchemy Enum columns."""

from enum import StrEnum


class UserRole(StrEnum):
    STUDENT = "student"
    ADMIN = "admin"
    CREATOR = "creator"


class ProjectSourceType(StrEnum):
    ZIP = "zip"
    GITHUB = "github"
    INTERNAL = "internal"


class ProjectStatus(StrEnum):
    DRAFT = "draft"
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class ReviewStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    NEEDS_CHANGES = "needs_changes"


class UploadStatus(StrEnum):
    PENDING = "pending"
    UPLOADING = "uploading"
    STORED = "stored"
    FAILED = "failed"


class ScanStatus(StrEnum):
    PENDING = "pending"
    SCANNING = "scanning"
    CLEAN = "clean"
    FLAGGED = "flagged"
    FAILED = "failed"


class JobType(StrEnum):
    INGESTION = "ingestion"
    ANALYSIS = "analysis"
    EXPLANATION = "explanation"
    EMBEDDING = "embedding"
    FULL_PIPELINE = "full_pipeline"


class JobStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    RETRY = "retry"


class FileRole(StrEnum):
    FRONTEND = "frontend"
    BACKEND = "backend"
    DATABASE = "database"
    CONFIG = "config"
    TEST = "test"
    AI = "ai"
    DEVOPS = "devops"
    DOCS = "docs"
    UNKNOWN = "unknown"


class ModuleType(StrEnum):
    FRONTEND = "frontend"
    BACKEND = "backend"
    DATABASE = "database"
    AI = "ai"
    DEVOPS = "devops"
    SHARED = "shared"
    UNKNOWN = "unknown"


class DependencyEcosystem(StrEnum):
    NPM = "npm"
    PIP = "pip"
    NUGET = "nuget"
    MAVEN = "maven"
    GRADLE = "gradle"
    DOCKER = "docker"
    UNKNOWN = "unknown"


class EntityType(StrEnum):
    TABLE = "table"
    MODEL = "model"
    COLLECTION = "collection"
    SCHEMA = "schema"


class RelationType(StrEnum):
    CALLS = "calls"
    IMPORTS = "imports"
    USES = "uses"
    READS = "reads"
    WRITES = "writes"
    ROUTES_TO = "routes_to"
    DEPENDS_ON = "depends_on"


class ExplanationSectionType(StrEnum):
    OVERVIEW = "overview"
    BASICS = "basics"
    ARCHITECTURE = "architecture"
    STRUCTURE = "structure"
    FRONTEND = "frontend"
    BACKEND = "backend"
    DATABASE = "database"
    AI = "ai"
    API_FLOW = "api_flow"
    CODE_FLOW = "code_flow"
    VIVA = "viva"
    INDUSTRY = "industry"
    LEARNING_ROADMAP = "learning_roadmap"


class DiagramType(StrEnum):
    ARCHITECTURE = "architecture"
    SEQUENCE = "sequence"
    DATABASE = "database"
    MODULE = "module"
    API_FLOW = "api_flow"


class DifficultyLevel(StrEnum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class ResourceType(StrEnum):
    DOCS = "docs"
    VIDEO = "video"
    ARTICLE = "article"
    INTERNAL = "internal"


class AnswerLevel(StrEnum):
    BEGINNER = "beginner"
    VIVA = "viva"
    INDUSTRY = "industry"
