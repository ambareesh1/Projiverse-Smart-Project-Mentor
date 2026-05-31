# Projiverse API

FastAPI backend for project upload, static analysis, AI explanation generation, and RAG Q&A.

## Prerequisites

- Python 3.11+
- PostgreSQL 16 (via Docker Compose from monorepo root)
- Redis 7 (optional for future workers)

## Quick start

```bash
# From monorepo root
docker compose up -d

cd apps/api
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate

pip install -e ".[dev]"
cp .env.example .env
alembic upgrade head

uvicorn app.main:app --reload --port 8000
```

- API: http://localhost:8000  
- OpenAPI docs: http://localhost:8000/docs  
- Health: http://localhost:8000/health  

## Environment variables

Copy `.env.example` to `.env`. Key settings:

| Variable | Description |
|----------|-------------|
| `DATABASE_URL` | PostgreSQL connection string |
| `CORS_ORIGINS` | Comma-separated allowed origins |
| `DEBUG` | Enable `/docs` and SQL echo |
| `RATE_LIMIT_ENABLED` | Toggle rate-limit middleware (placeholder) |
| `DEFAULT_PAGE_SIZE` | Default pagination size |

## API response format

All `/api/v1` endpoints return a consistent envelope:

**Success**

```json
{
  "success": true,
  "data": {},
  "message": "..."
}
```

**Error**

```json
{
  "success": false,
  "error": {
    "code": "PROJECT_NOT_FOUND",
    "message": "Project not found"
  }
}
```

## Project endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/projects` | Create project |
| GET | `/api/v1/projects` | List projects (`?status=`, `?page=`, `?page_size=`) |
| GET | `/api/v1/projects/{id}` | Get project |
| DELETE | `/api/v1/projects/{id}` | Delete project |
| GET | `/api/v1/projects/{id}/status` | Processing status |
| GET | `/api/v1/projects/{id}/explanations` | Generated explanations |
| GET | `/api/v1/projects/{id}/diagrams` | Mermaid diagrams |
| GET | `/api/v1/projects/{id}/glossary` | Glossary terms |
| GET | `/api/v1/projects/{id}/files` | Indexed files |
| GET | `/api/v1/projects/{id}/modules` | Detected modules |

### Example: create project

```bash
curl -X POST http://localhost:8000/api/v1/projects \
  -H "Content-Type: application/json" \
  -d '{
    "owner_user_id": "11111111-1111-4111-8111-111111111111",
    "title": "My Mini Project",
    "source_type": "zip",
    "description": "Final year project"
  }'
```

Seed user UUID (`11111111-...`) is created by `alembic upgrade head`.

## Architecture layers

```
HTTP Request
  → middleware (request ID, rate limit placeholder, CORS)
  → api/routes/        # thin controllers, no business logic
  → services/          # business rules, transactions
  → repositories/      # SQLAlchemy queries
  → models/            # ORM entities
```

## Database migrations

```bash
alembic upgrade head          # create tables + seed data
python -m app.db.seed         # idempotent re-seed
make db-migrate               # from monorepo root
```

## Testing

```bash
pytest                        # unit tests (no DB required)
pytest -m integration         # repository tests (requires PostgreSQL)
```

## Package layout

| Path | Purpose |
|------|---------|
| `app/api/` | HTTP routes and dependency injection |
| `app/core/` | Config, logging, middleware, exception handlers |
| `app/models/` | SQLAlchemy ORM models |
| `app/schemas/` | Pydantic request/response schemas |
| `app/services/` | Business logic orchestration |
| `app/repositories/` | Database access layer |
| `app/workers/` | Celery/RQ background tasks |
| `app/ai/` | LLM clients and prompt templates |
| `app/parsers/` | ZIP/GitHub ingestion, file tree |
| `app/analyzers/` | Tech stack and structure detection |
| `app/db/` | Engine, session, Alembic, seed |
| `app/utils/` | Shared helpers |
| `app/tests/` | Pytest suite |
