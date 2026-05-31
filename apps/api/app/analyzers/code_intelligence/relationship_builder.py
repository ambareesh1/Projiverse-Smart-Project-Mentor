"""Build cross-file relationships from parsed file intelligence."""

from __future__ import annotations

from app.analyzers.code_intelligence.types import FileIntelligence, RelationshipDetection


def build_relationships(files: list[FileIntelligence]) -> list[RelationshipDetection]:
    relationships: list[RelationshipDetection] = []
    backend_routes: list[tuple[str, str, str | None]] = []

    for file_intel in files:
        for imported in file_intel.imports:
            relationships.append(
                RelationshipDetection(
                    source_type="file",
                    source_name=file_intel.file_path,
                    source_file=file_intel.file_path,
                    relation_type="imports",
                    target_type="module",
                    target_name=imported,
                    confidence_score=0.85,
                ),
            )

        for route in file_intel.api_routes:
            backend_routes.append((route.method, route.path, route.handler_name))

        relationships.extend(_layer_relationships(file_intel))

    relationships.extend(_frontend_to_backend_links(files, backend_routes))
    return _dedupe_relationships(relationships)


def _layer_relationships(file_intel: FileIntelligence) -> list[RelationshipDetection]:
    rels: list[RelationshipDetection] = []
    path = file_intel.file_path.lower()
    symbols = {symbol.name for symbol in file_intel.detected_symbols}

    if "controller" in path:
        for imported in file_intel.imports:
            if "service" in imported.lower():
                rels.append(
                    RelationshipDetection(
                        source_type="controller",
                        source_name=file_intel.file_path,
                        source_file=file_intel.file_path,
                        relation_type="uses",
                        target_type="service",
                        target_name=imported,
                        confidence_score=0.62,
                    ),
                )

    if "service" in path:
        for imported in file_intel.imports:
            lowered = imported.lower()
            if "repository" in lowered or "repo" in lowered:
                rels.append(
                    RelationshipDetection(
                        source_type="service",
                        source_name=file_intel.file_path,
                        source_file=file_intel.file_path,
                        relation_type="uses",
                        target_type="repository",
                        target_name=imported,
                        confidence_score=0.64,
                    ),
                )

    if "repository" in path:
        for entity in file_intel.db_entities:
            rels.append(
                RelationshipDetection(
                    source_type="repository",
                    source_name=file_intel.file_path,
                    source_file=file_intel.file_path,
                    relation_type="reads",
                    target_type="db_entity",
                    target_name=entity.name,
                    confidence_score=0.58,
                ),
            )
        for symbol in symbols:
            if symbol.endswith("Model") or symbol.endswith("Entity"):
                rels.append(
                    RelationshipDetection(
                        source_type="repository",
                        source_name=file_intel.file_path,
                        source_file=file_intel.file_path,
                        relation_type="reads",
                        target_type="db_entity",
                        target_name=symbol,
                        confidence_score=0.55,
                    ),
                )

    return rels


def _frontend_to_backend_links(
    files: list[FileIntelligence],
    backend_routes: list[tuple[str, str, str | None]],
) -> list[RelationshipDetection]:
    rels: list[RelationshipDetection] = []
    if not backend_routes:
        return rels

    for file_intel in files:
        path_lower = file_intel.file_path.lower()
        is_frontend = "frontend" in path_lower or "components" in path_lower
        has_http = any(call.call_type.startswith("http") for call in file_intel.external_calls)
        if not is_frontend and not has_http:
            continue

        for call in file_intel.external_calls:
            if not call.call_type.startswith("http"):
                continue
            matched = _match_route(call.target, backend_routes)
            if matched is None:
                continue
            method, path, handler = matched
            rels.append(
                RelationshipDetection(
                    source_type="frontend_service",
                    source_name=file_intel.file_path,
                    source_file=file_intel.file_path,
                    relation_type="routes_to",
                    target_type="api_endpoint",
                    target_name=f"{method} {path}",
                    confidence_score=min(call.confidence_score, 0.7),
                ),
            )
            if handler:
                rels.append(
                    RelationshipDetection(
                        source_type="frontend_service",
                        source_name=file_intel.file_path,
                        source_file=file_intel.file_path,
                        relation_type="calls",
                        target_type="handler",
                        target_name=handler,
                        confidence_score=0.55,
                    ),
                )
    return rels


def _match_route(
    url: str,
    backend_routes: list[tuple[str, str, str | None]],
) -> tuple[str, str, str | None] | None:
    normalized = url.split("?")[0]
    for method, path, handler in backend_routes:
        if path in normalized or normalized.endswith(path):
            return method, path, handler
    return None


def _dedupe_relationships(
    relationships: list[RelationshipDetection],
) -> list[RelationshipDetection]:
    seen: set[tuple] = set()
    unique: list[RelationshipDetection] = []
    for rel in relationships:
        key = (
            rel.source_file,
            rel.relation_type,
            rel.target_type,
            rel.target_name,
        )
        if key in seen:
            continue
        seen.add(key)
        unique.append(rel)
    return unique
