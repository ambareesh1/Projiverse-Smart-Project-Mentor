"""CodeIntelligenceAnalyzerService unit tests."""

from __future__ import annotations

from app.analyzers.code_intelligence_analyzer_service import (
    CodeIntelligenceAnalyzerService,
    SourceFileInput,
)
from app.tests.fixtures.code_intelligence_samples import (
    SAMPLE_DOTNET_CONTROLLER,
    SAMPLE_EXPRESS_ROUTES,
    SAMPLE_FASTAPI_ROUTES,
    SAMPLE_JAVA_CONTROLLER,
    SAMPLE_PYTHON_MODEL,
    SAMPLE_REACT_COMPONENT,
    SAMPLE_SQL_SCHEMA,
)


def test_fastapi_route_and_service_detection():
    service = CodeIntelligenceAnalyzerService()
    result = service.analyze(
        [
            SourceFileInput(
                path="backend/app/routes/users.py",
                language="python",
                extension="py",
                content=SAMPLE_FASTAPI_ROUTES,
            ),
        ],
    )

    assert len(result.api_endpoints) >= 2
    methods = {route.method for route in result.api_endpoints}
    assert "GET" in methods and "POST" in methods
    file_intel = result.files[0]
    assert any(symbol.kind == "function" for symbol in file_intel.detected_symbols)
    assert any("UserService" in item for item in file_intel.imports)
    assert any(rel.relation_type == "imports" for rel in result.relationships)


def test_express_and_react_frontend_calls():
    service = CodeIntelligenceAnalyzerService()
    result = service.analyze(
        [
            SourceFileInput(
                path="backend/server.js",
                language="javascript",
                extension="js",
                content=SAMPLE_EXPRESS_ROUTES,
            ),
            SourceFileInput(
                path="frontend/src/components/LoginForm.tsx",
                language="typescript",
                extension="tsx",
                content=SAMPLE_REACT_COMPONENT,
            ),
        ],
    )

    assert any(route.path == "/api/items" for route in result.api_endpoints)
    react = next(file for file in result.files if file.file_path.endswith("LoginForm.tsx"))
    assert any(symbol.kind == "react_component" for symbol in react.detected_symbols)
    assert any(call.call_type.startswith("http") for call in react.external_calls)
    assert any(rel.relation_type == "routes_to" for rel in result.relationships)


def test_dotnet_controller_routes():
    service = CodeIntelligenceAnalyzerService()
    result = service.analyze(
        [
            SourceFileInput(
                path="backend/Controllers/ProductsController.cs",
                language="csharp",
                extension="cs",
                content=SAMPLE_DOTNET_CONTROLLER,
            ),
        ],
    )

    assert result.files[0].detected_symbols
    assert any(symbol.kind == "controller" for symbol in result.files[0].detected_symbols)
    assert len(result.api_endpoints) >= 1


def test_sql_and_python_model_entities():
    service = CodeIntelligenceAnalyzerService()
    result = service.analyze(
        [
            SourceFileInput(
                path="database/schema.sql",
                language="sql",
                extension="sql",
                content=SAMPLE_SQL_SCHEMA,
            ),
            SourceFileInput(
                path="backend/app/models/user.py",
                language="python",
                extension="py",
                content=SAMPLE_PYTHON_MODEL,
            ),
        ],
    )

    entity_names = {entity.name for entity in result.db_entities}
    assert "users" in entity_names
    assert "User" in entity_names


def test_java_controller_detection():
    service = CodeIntelligenceAnalyzerService()
    result = service.analyze(
        [
            SourceFileInput(
                path="backend/src/OrderController.java",
                language="java",
                extension="java",
                content=SAMPLE_JAVA_CONTROLLER,
            ),
        ],
    )

    assert any(symbol.name == "OrderController" for symbol in result.files[0].detected_symbols)
    assert any(route.path == "/" for route in result.api_endpoints)


def test_summary_mentions_confidence():
    service = CodeIntelligenceAnalyzerService()
    result = service.analyze(
        [
            SourceFileInput(
                path="backend/routes.py",
                language="python",
                extension="py",
                content=SAMPLE_FASTAPI_ROUTES,
            ),
        ],
    )
    assert "confidence" in result.summary.lower()
