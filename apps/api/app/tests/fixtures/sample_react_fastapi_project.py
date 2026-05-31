"""Sample React + FastAPI + PostgreSQL college project for E2E tests."""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

from app.tests.fixtures.tech_stack_manifests import (
    SAMPLE_ENV_EXAMPLE,
    SAMPLE_FASTAPI_REQUIREMENTS,
    SAMPLE_REACT_FASTAPI_PACKAGE_JSON,
)

# Stable IDs referenced in docs/e2e-test-plan.md
E2E_USER_ID = "11111111-1111-4111-8111-111111111111"
E2E_PROJECT_TITLE = "Shop Mentor Demo"

SAMPLE_APP_TSX = """\
import { useEffect, useState } from "react";

export default function App() {
  const [items, setItems] = useState([]);

  useEffect(() => {
    fetch("http://localhost:8000/api/v1/items")
      .then((res) => res.json())
      .then(setItems);
  }, []);

  return <main>{items.length} items loaded</main>;
}
"""

SAMPLE_MAIN_PY = """\
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes.items import router as items_router

app = FastAPI(title="Shop API")
app.add_middleware(CORSMiddleware, allow_origins=["*"])
app.include_router(items_router, prefix="/api/v1")
"""

SAMPLE_ITEMS_ROUTE = """\
from fastapi import APIRouter
from app.models.item import Item

router = APIRouter()

@router.get("/items")
def list_items():
    return [{"id": 1, "name": "Demo item"}]
"""

SAMPLE_ITEM_MODEL = """\
from sqlalchemy import Column, Integer, String
from app.db.base import Base

class Item(Base):
    __tablename__ = "items"
    id = Column(Integer, primary_key=True)
    name = Column(String(120), nullable=False)
"""

SAMPLE_MIGRATION_SQL = """\
CREATE TABLE items (
    id SERIAL PRIMARY KEY,
    name VARCHAR(120) NOT NULL
);
CREATE INDEX idx_items_name ON items(name);
"""

SAMPLE_README = """\
# Shop Mentor Demo

College project with React frontend, FastAPI backend, and PostgreSQL database.
The frontend calls the backend REST API to list shop items.
"""

# Full-stack file tree (paths → text content)
FULL_STACK_FILES: dict[str, str] = {
    "README.md": SAMPLE_README,
    "frontend/package.json": SAMPLE_REACT_FASTAPI_PACKAGE_JSON,
    "frontend/src/App.tsx": SAMPLE_APP_TSX,
    "frontend/src/main.tsx": 'import App from "./App";\nexport default App;\n',
    "backend/requirements.txt": SAMPLE_FASTAPI_REQUIREMENTS,
    "backend/app/main.py": SAMPLE_MAIN_PY,
    "backend/app/routes/items.py": SAMPLE_ITEMS_ROUTE,
    "backend/app/models/item.py": SAMPLE_ITEM_MODEL,
    "database/migrations/001_init.sql": SAMPLE_MIGRATION_SQL,
    ".env.example": SAMPLE_ENV_EXAMPLE,
}

# Frontend-only variant for "missing backend" failure scenario
FRONTEND_ONLY_FILES: dict[str, str] = {
    "README.md": "# Frontend only SPA\n",
    "frontend/package.json": SAMPLE_REACT_FASTAPI_PACKAGE_JSON,
    "frontend/src/App.tsx": SAMPLE_APP_TSX,
}

# Expected outputs for assertions and documentation
EXPECTED_TECH_STACK = {
    "frontend_framework": "React",
    "backend_framework": "FastAPI",
    "database_type": "PostgreSQL",
}

EXPECTED_LEARN_SECTIONS = [
    "overview",
    "basics",
    "architecture",
    "structure",
    "frontend",
    "backend",
    "database",
    "viva",
]

EXPECTED_ASK_QUESTION = "Explain how frontend talks to backend"

EXPECTED_ASK_KEYWORDS = ("frontend", "backend", "api", "fetch")


def write_project_tree(root: Path, files: dict[str, str] | None = None) -> Path:
    """Materialize sample project files under root."""
    files = files or FULL_STACK_FILES
    for rel_path, content in files.items():
        target = root / rel_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    return root


def build_project_zip(files: dict[str, str] | None = None) -> bytes:
    """Build an in-memory ZIP archive from the sample file map."""
    files = files or FULL_STACK_FILES
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for rel_path, content in files.items():
            archive.writestr(rel_path, content)
    return buffer.getvalue()


def project_file_refs(files: dict[str, str] | None = None) -> list[tuple[str, str]]:
    """Return (path, file_name) pairs for analyzer inputs."""
    files = files or FULL_STACK_FILES
    return [(path, Path(path).name) for path in files.keys()]
