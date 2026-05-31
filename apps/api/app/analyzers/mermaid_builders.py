"""Rule-based Mermaid diagram builders grounded in project analysis."""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.models.enums import DiagramType
from app.repositories.project_child_repository import (
    ProjectApiEndpointRepository,
    ProjectDatabaseEntityRepository,
    ProjectModuleRepository,
)
from app.services.explanation_context import ExplanationContext

_SAFE = re.compile(r"[^a-zA-Z0-9_]")


@dataclass
class DiagramDraft:
    diagram_type: DiagramType
    title: str
    mermaid_code: str
    explanation: str


class MermaidDiagramBuilder:
    """Builds simple, student-friendly Mermaid diagrams from analysis context."""

    def __init__(
        self,
        *,
        api_endpoints: ProjectApiEndpointRepository | None = None,
        db_entities: ProjectDatabaseEntityRepository | None = None,
        modules: ProjectModuleRepository | None = None,
    ) -> None:
        self._api_endpoints = api_endpoints
        self._db_entities = db_entities
        self._modules = modules

    def build_all(self, context: ExplanationContext) -> list[DiagramDraft]:
        drafts = [
            self.build_architecture(context),
            self.build_sequence(context),
            self.build_module(context),
        ]
        if context.has_database:
            db_diagram = self.build_database(context)
            if db_diagram is not None:
                drafts.append(db_diagram)
        api_diagram = self.build_api_flow(context)
        if api_diagram is not None:
            drafts.append(api_diagram)
        return drafts

    def build_architecture(self, context: ExplanationContext) -> DiagramDraft:
        lines = ["flowchart LR"]
        lines.append('    User(["Student User"])')

        nodes: list[str] = ["User"]
        if context.has_frontend:
            label = context.tech_stack_summary.frontend.framework
            lines.append(f'    Frontend["{label} Frontend"]')
            nodes.append("Frontend")
        if context.has_backend:
            label = context.tech_stack_summary.backend.framework
            lines.append(f'    Backend["{label} Backend"]')
            nodes.append("Backend")
        if context.has_database:
            label = context.tech_stack_summary.database.type
            lines.append(f'    Database[("{label} Database")]')
            nodes.append("Database")
        if context.has_ai:
            lines.append('    AI["AI / ML Module"]')
            nodes.append("AI")
        if context.has_auth:
            lines.append('    Auth["Authentication Service"]')
            nodes.append("Auth")

        for left, right in zip(nodes, nodes[1:], strict=False):
            lines.append(f"    {left} --> {right}")

        if len(nodes) == 1:
            lines.append('    App["Application Code"]')
            lines.append("    User --> App")

        explanation = (
            f"This diagram shows how a student user interacts with the main parts of "
            f"'{context.project_title}'. "
        )
        if context.has_frontend and context.has_backend:
            explanation += "The frontend handles the UI and talks to the backend API."
        elif context.has_frontend:
            explanation += "This project appears to be frontend-focused."
        elif context.has_backend:
            explanation += "This project is mainly backend-focused."
        else:
            explanation += "Only limited architecture signals were found in the codebase."

        return DiagramDraft(
            diagram_type=DiagramType.ARCHITECTURE,
            title="High-Level Architecture",
            mermaid_code="\n".join(lines),
            explanation=explanation,
        )

    def build_sequence(self, context: ExplanationContext) -> DiagramDraft:
        action, endpoint = self._pick_main_action(context)
        lines = ["sequenceDiagram", "    actor User as Student"]

        participants: list[tuple[str, str]] = []
        if context.has_frontend:
            participants.append(("FE", "Frontend"))
            lines.append("    participant FE as Frontend")
        if context.has_backend:
            participants.append(("BE", "Backend"))
            lines.append("    participant BE as Backend")
        if context.has_database:
            participants.append(("DB", "Database"))
            lines.append("    participant DB as Database")

        if not participants:
            lines.append("    participant App as Application")
            lines.append(f"    User->>App: {action}")
            lines.append("    App-->>User: Response")
        else:
            if context.has_frontend:
                lines.append(f"    User->>FE: {action}")
                if context.has_backend:
                    lines.append(f"    FE->>BE: {endpoint}")
            elif context.has_backend:
                lines.append(f"    User->>BE: {action}")

            if context.has_backend and context.has_database:
                lines.append("    BE->>DB: Read or write data")
                lines.append("    DB-->>BE: Data result")

            if context.has_frontend and context.has_backend:
                lines.append("    BE-->>FE: API response")
                lines.append("    FE-->>User: Show result")
            elif context.has_frontend:
                lines.append("    FE-->>User: Show result")
            elif context.has_backend:
                lines.append("    BE-->>User: API response")

        explanation = (
            f"Step-by-step flow for '{action}' in {context.project_title}. "
            "Follow the arrows from the student action to the response."
        )
        if not context.has_backend:
            explanation += " A dedicated backend layer was not clearly detected."

        return DiagramDraft(
            diagram_type=DiagramType.SEQUENCE,
            title="Request Flow Sequence",
            mermaid_code="\n".join(lines),
            explanation=explanation,
        )

    def build_module(self, context: ExplanationContext) -> DiagramDraft:
        module_rows = []
        if self._modules is not None:
            module_rows = self._modules.list_all_by_project(context.project_id)

        lines = ["flowchart TB"]
        node_ids: list[str] = []

        detected = {
            "frontend": context.has_frontend,
            "backend": context.has_backend,
            "database": context.has_database,
            "ai": context.has_ai,
            "devops": context.has_devops,
        }

        for key, present in detected.items():
            if not present:
                continue
            node_id = key.capitalize()
            label = self._module_label(key, context, module_rows)
            lines.append(f'    subgraph {node_id}["{label}"]')
            lines.append(f"        {node_id}Core[Core files]")
            lines.append("    end")
            node_ids.append(node_id)

        for left, right in zip(node_ids, node_ids[1:], strict=False):
            lines.append(f"    {left} --> {right}")

        if not node_ids:
            lines.append('    Project["Project Codebase"]')

        explanation = (
            "Shows the main modules detected in this project and how they relate. "
            "Modules are included only when supported by project analysis."
        )
        return DiagramDraft(
            diagram_type=DiagramType.MODULE,
            title="Module Interaction",
            mermaid_code="\n".join(lines),
            explanation=explanation,
        )

    def build_database(self, context: ExplanationContext) -> DiagramDraft | None:
        if not context.has_database:
            return None
        entities = []
        if self._db_entities is not None:
            entities = self._db_entities.list_all_by_project(context.project_id)[:5]
        if not entities:
            return None

        lines = ["erDiagram"]
        names = [_safe_entity_name(item.entity_name) for item in entities]

        for safe_name in names:
            lines.append(f"    {safe_name} {{")
            lines.append("        string id")
            lines.append("        string name")
            lines.append("    }")

        if len(names) >= 2:
            lines.append(f"    {names[0]} ||--o{{ {names[1]} : relates_to")

        explanation = (
            "Shows the main database entities detected in this project. "
            "Relationships are simplified for learning purposes."
        )
        return DiagramDraft(
            diagram_type=DiagramType.DATABASE,
            title="Database Entity Diagram",
            mermaid_code="\n".join(lines),
            explanation=explanation,
        )

    def build_api_flow(self, context: ExplanationContext) -> DiagramDraft | None:
        endpoints = []
        if self._api_endpoints is not None:
            endpoints = self._api_endpoints.list_all_by_project(context.project_id)[:6]
        if not endpoints:
            return None

        lines = ["flowchart LR"]
        if context.has_frontend:
            lines.append('    Client["Frontend API Client"]')
            source = "Client"
        else:
            lines.append('    Caller["API Caller"]')
            source = "Caller"

        for index, endpoint in enumerate(endpoints):
            node = f"EP{index}"
            label = f"{endpoint.method} {endpoint.path}"
            lines.append(f'    {node}["{label}"]')
            lines.append(f"    {source} --> {node}")

        explanation = (
            "Shows how the frontend (or API client) calls important backend endpoints. "
            "Each arrow represents an HTTP request detected in the codebase."
        )
        return DiagramDraft(
            diagram_type=DiagramType.API_FLOW,
            title="API Flow",
            mermaid_code="\n".join(lines),
            explanation=explanation,
        )

    def _pick_main_action(self, context: ExplanationContext) -> tuple[str, str]:
        if context.has_auth:
            return "Submit login form", "POST /api/login"
        endpoints = []
        if self._api_endpoints is not None:
            endpoints = self._api_endpoints.list_all_by_project(context.project_id)
        if endpoints:
            first = endpoints[0]
            return "Use main feature", f"{first.method} {first.path}"
        return "Open application", "Load main page"

    def _module_label(self, key: str, context: ExplanationContext, module_rows) -> str:
        for row in module_rows:
            if row.module_type.value == key:
                return row.name
        defaults = {
            "frontend": f"{context.tech_stack_summary.frontend.framework} Frontend",
            "backend": f"{context.tech_stack_summary.backend.framework} Backend",
            "database": f"{context.tech_stack_summary.database.type} Database",
            "ai": "AI / ML Module",
            "devops": "DevOps Module",
        }
        return defaults.get(key, key.capitalize())


def _safe_entity_name(name: str) -> str:
    cleaned = _SAFE.sub("_", name).strip("_")
    if not cleaned:
        return "Entity"
    if cleaned[0].isdigit():
        return f"E_{cleaned}"
    return cleaned
