# Projiverse Project Mentor AI

Production-ready monorepo for **Projiverse Project Mentor** — an academic project intelligence engine that helps students understand uploaded codebases from basics through industry-level architecture.

## Repository structure

```
Projiverse-Smart-Project-Mentor/
├── apps/
│   ├── web/          # Next.js frontend (App Router, Tailwind, shadcn/ui)
│   └── api/          # FastAPI backend (analysis, AI, workers)
├── packages/
│   └── shared/       # Shared TypeScript types and API contracts
├── infra/            # Docker, DB init, helper scripts
└── docs/             # Architecture, API contracts, setup, security
```

## Prerequisites

- **Node.js** 20+
- **Python** 3.11+
- **Docker** & Docker Compose (for PostgreSQL and Redis)
- **Git**

## Quick start

### 1. Clone and install

```bash
git clone https://github.com/ambareesh1/Projiverse-Smart-Project-Mentor.git
cd Projiverse-Smart-Project-Mentor

# Frontend + shared packages
npm install

# Backend (recommended: use a virtual environment)
cd apps/api
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
cd ../..
```

Or use the Makefile (Git Bash / WSL / macOS / Linux):

```bash
make install
```

### 2. Environment variables

```bash
cp apps/web/.env.example apps/web/.env.local
cp apps/api/.env.example apps/api/.env
```

Edit both files with your local values. Defaults work with `docker-compose.yml`.

### 3. Start infrastructure

```bash
docker compose up -d
# or: make infra-up
```

### 4. Run development servers

**Terminal 1 — API:**

```bash
cd apps/api
uvicorn app.main:app --reload --port 8000
# or from root: make dev-api
```

**Terminal 2 — Web:**

```bash
cd apps/web
npm run dev
# or from root: npm run dev:web
```

- Frontend: http://localhost:3000  
- API docs: http://localhost:8000/docs  

## Common commands

| Command | Description |
|---------|-------------|
| `make infra-up` | Start PostgreSQL + Redis |
| `make infra-down` | Stop containers |
| `make dev-web` | Next.js dev server |
| `make dev-api` | FastAPI with reload |
| `make lint` | Lint web + API |
| `make test-api` | Run backend tests |

Windows users can run the equivalent `npm` / `uvicorn` / `docker compose` commands directly (see [docs/development-setup.md](docs/development-setup.md)).

## Where to add new code

| Area | Location |
|------|----------|
| UI pages & routes | `apps/web/app/` |
| Reusable UI | `apps/web/components/` |
| Feature modules | `apps/web/features/` |
| API routes | `apps/api/app/api/` |
| Business logic | `apps/api/app/services/` |
| DB models | `apps/api/app/models/` |
| Background jobs | `apps/api/app/workers/` |
| LLM prompts | `apps/api/app/ai/prompts/` |
| Code parsing | `apps/api/app/parsers/` |
| Static analysis | `apps/api/app/analyzers/` |
| Shared types | `packages/shared/src/` |

See [docs/architecture.md](docs/architecture.md) for the full system design.

## Documentation

- [Implementation roadmap](docs/implementation-roadmap.md)
- [Architecture](docs/architecture.md)
- [API contracts](docs/api-contracts.md)
- [Development setup](docs/development-setup.md)
- [Security notes](docs/security-notes.md)

## License

Proprietary — Projiverse. All rights reserved.
