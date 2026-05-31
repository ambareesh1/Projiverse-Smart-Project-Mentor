# Development Setup

## Prerequisites

| Tool | Version |
|------|---------|
| Node.js | 20+ |
| npm | 10+ |
| Python | 3.11+ |
| Docker Desktop | latest |
| Git | latest |

## Option A — Automated setup

**macOS / Linux / Git Bash:**

```bash
chmod +x infra/scripts/setup-dev.sh
./infra/scripts/setup-dev.sh
```

**Windows (CMD/PowerShell):**

```bat
infra\scripts\setup-dev.bat
```

## Option B — Manual setup

### 1. Environment files

```bash
cp apps/web/.env.example apps/web/.env.local
cp apps/api/.env.example apps/api/.env
```

### 2. Install dependencies

```bash
# From repo root
npm install

cd apps/api
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
```

### 3. Start PostgreSQL and Redis

```bash
docker compose up -d
```

Verify:

```bash
docker compose ps
```

### 4. Run API

```bash
cd apps/api
uvicorn app.main:app --reload --port 8000
```

Open http://localhost:8000/docs

### 5. Run web

```bash
cd apps/web
npm run dev
```

Open http://localhost:3000

## Linting

```bash
# Frontend
cd apps/web && npm run lint

# Backend
cd apps/api && ruff check app && ruff format --check app

# Or from root
make lint
```

## Testing

```bash
cd apps/api && pytest
# or: make test-api
```

## Database migrations (when models exist)

```bash
cd apps/api
alembic revision --autogenerate -m "description"
alembic upgrade head
```

## Troubleshooting

| Issue | Fix |
|-------|-----|
| Port 5432 in use | Change `POSTGRES_PORT` in docker-compose or stop local Postgres |
| CORS errors | Ensure `CORS_ORIGINS` in `apps/api/.env` includes `http://localhost:3000` |
| Module not found (Python) | Activate `.venv` and run `pip install -e ".[dev]"` |
| Workspace package not found | Run `npm install` from monorepo root |

## IDE recommendations

- **VS Code / Cursor** — Python, Pylance, ESLint, Tailwind CSS IntelliSense
- Format Python with Ruff; TypeScript with Prettier (optional, not yet configured)
