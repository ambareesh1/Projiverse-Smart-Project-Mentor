"""Shared types for code intelligence analysis."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class DetectedSymbol:
    name: str
    kind: str
    line: int | None = None
    confidence_score: float = 0.8


@dataclass
class ApiRouteDetection:
    method: str
    path: str
    handler_name: str | None = None
    confidence_score: float = 0.8


@dataclass
class DbEntityDetection:
    name: str
    entity_type: str
    confidence_score: float = 0.8
    fields: list[str] = field(default_factory=list)


@dataclass
class ExternalCallDetection:
    target: str
    call_type: str
    confidence_score: float = 0.6


@dataclass
class FileIntelligence:
    file_path: str
    language: str | None = None
    detected_symbols: list[DetectedSymbol] = field(default_factory=list)
    imports: list[str] = field(default_factory=list)
    exports: list[str] = field(default_factory=list)
    api_routes: list[ApiRouteDetection] = field(default_factory=list)
    db_entities: list[DbEntityDetection] = field(default_factory=list)
    external_calls: list[ExternalCallDetection] = field(default_factory=list)
    auth_related: bool = False
    ai_related: bool = False


@dataclass
class RelationshipDetection:
    source_type: str
    source_name: str
    source_file: str
    relation_type: str
    target_type: str
    target_name: str
    target_file: str | None = None
    confidence_score: float = 0.6


@dataclass
class CodeIntelligenceResult:
    files: list[FileIntelligence] = field(default_factory=list)
    api_endpoints: list[ApiRouteDetection] = field(default_factory=list)
    db_entities: list[DbEntityDetection] = field(default_factory=list)
    relationships: list[RelationshipDetection] = field(default_factory=list)
    summary: str = ""
