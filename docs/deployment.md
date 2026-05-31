# Deployment Guide

This guide covers local Docker deployment and production hosting options for **Projiverse Project Mentor AI**.

> Never commit real secrets. Use platform secret managers and the example env files only as templates.

---

## Architecture overview

```text
Browser → Next.js (Vercel or Docker)
              ↓
         FastAPI API (Railway / Render / Docker)
              ↓
    PostgreSQL (Neon / Supabase / Docker)
    Redis (Upstash / Docker)
    File storage (local volume / Cloudflare R2 later)
    OpenRouter (LLM) + ElevenLabs (voice, optional)
```

---

## Local full stack (Docker Compose)

### Prerequisites

- Docker Desktop (or Docker Engine + Compose v2)
- Git

### Steps

```bash
# From repo root
cp .env.docker.example .env.docker

# Optional: edit .env.docker for API keys or mock mode
docker compose --env-file .env.docker up --build
```

| Service | URL | Notes |
|---------|-----|-------|
| Frontend | http://localhost:3000 | Next.js production build |
| Backend | http://localhost:8000 | FastAPI + auto migrations |
| API docs | http://localhost:8000/docs | When `DEBUG=true` |
| PostgreSQL | localhost:5432 | User/db from `.env.docker` |
| Redis | localhost:6379 | |

### Infra only (postgres + redis)

Useful when running API and web natively on the host:

```bash
docker compose up -d postgres redis
make dev-api    # terminal 1
make dev-web    # terminal 2
```

### Build images individually

```bash
docker build -f infra/docker/Dockerfile.api -t projiverse-api .
docker build -f infra/docker/Dockerfile.web \
  --build-arg NEXT_PUBLIC_API_BASE_URL=http://localhost:8000 \
  -t projiverse-web .
```

### Volumes

- `postgres_data` — database files
- `redis_data` — Redis persistence
- `api_storage` — uploads, voice audio (`STORAGE_ROOT`)

---

## Environment variables

### Backend (required for production)

| Variable | Example | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `postgresql+psycopg://user:pass@host:5432/db` | PostgreSQL connection string |
| `REDIS_URL` | `redis://default:pass@host:6379` | Redis for cache / future workers |
| `OPENROUTER_API_KEY` | `sk-or-v1-...` | LLM provider (or use `AI_MOCK_MODE=true` for demos) |
| `ELEVENLABS_API_KEY` | `...` | Voice synthesis (or `VOICE_MOCK_MODE=true`) |
| `STORAGE_ROOT` | `/data/storage` | Writable path for uploads and media |
| `MAX_UPLOAD_SIZE_MB` | `100` | Max ZIP upload size |
| `AI_MOCK_MODE` | `false` | `true` skips real LLM calls |
| `APP_ENV` | `production` | Enables strict config validation |
| `DEBUG` | `false` | Disables `/docs` in production |
| `CORS_ORIGINS` | `https://app.example.com` | Comma-separated frontend origins |
| `API_PUBLIC_BASE_URL` | `https://api.example.com` | Public URL for media links |
| `ADMIN_API_KEY` | `...` | Protects `/api/v1/admin/*` routes |
| `RUN_MIGRATIONS_ON_STARTUP` | `true` | Run `alembic upgrade head` on container start |
| `WEB_CONCURRENCY` | `2` | Uvicorn worker processes |

> Note: the setting is `MAX_UPLOAD_SIZE_MB`, not `MAX_UPLOAD_MB`.

### Frontend (build-time, public)

| Variable | Example | Description |
|----------|---------|-------------|
| `NEXT_PUBLIC_API_BASE_URL` | `https://api.example.com` | Browser-facing API origin (no `/api/v1` suffix) |
| `NEXT_PUBLIC_DEMO_USER_ID` | UUID | Demo owner until auth ships |
| `NEXT_PUBLIC_APP_NAME` | `Projiverse Project Mentor` | Display name |

`NEXT_PUBLIC_*` variables are embedded at **build time** on Vercel and Docker. Changing them requires a rebuild.

---

## Frontend — Vercel

### Recommended setup

1. Connect the GitHub repo to Vercel.
2. Set **Root Directory** to repository root (or configure as monorepo with app at `apps/web`).
3. **Framework:** Next.js  
4. **Build command:** `npm run build --workspace=apps/web`  
5. **Output:** default (standalone not required on Vercel)

### Environment variables (Vercel dashboard)

```env
NEXT_PUBLIC_API_BASE_URL=https://your-api.railway.app
NEXT_PUBLIC_DEMO_USER_ID=11111111-1111-4111-8111-111111111111
NEXT_PUBLIC_APP_NAME=Projiverse Project Mentor
```

### CORS

Add your Vercel domain to backend `CORS_ORIGINS`:

```env
CORS_ORIGINS=https://your-app.vercel.app,https://your-custom-domain.com
```

### Preview deployments

Each preview URL must be listed in `CORS_ORIGINS`, or use a wildcard strategy only if you accept the security trade-off (not recommended for production).

---

## Backend — Railway

### Setup

1. Create a new **Service** from the GitHub repo.
2. **Dockerfile path:** `infra/docker/Dockerfile.api`
3. **Root directory:** repository root
4. Add **PostgreSQL** and **Redis** plugins, or attach external Neon + Upstash URLs.

### Environment variables

```env
APP_ENV=production
DEBUG=false
DATABASE_URL=${{Postgres.DATABASE_URL}}
REDIS_URL=${{Redis.REDIS_URL}}
OPENROUTER_API_KEY=sk-or-v1-your-key-here
ELEVENLABS_API_KEY=your-key-here
STORAGE_ROOT=/data/storage
MAX_UPLOAD_SIZE_MB=100
AI_MOCK_MODE=false
CORS_ORIGINS=https://your-app.vercel.app
API_PUBLIC_BASE_URL=https://your-api.up.railway.app
ADMIN_API_KEY=your-admin-key-here
RUN_MIGRATIONS_ON_STARTUP=true
WEB_CONCURRENCY=2
RATE_LIMIT_ENABLED=true
```

### Persistent storage

Mount a **Volume** at `/data/storage` for uploads and generated audio. Without a volume, files are lost on redeploy.

### Health check

Railway health check path: `/health`

---

## Backend — Render

### Web service

| Setting | Value |
|---------|-------|
| Environment | Docker |
| Dockerfile | `infra/docker/Dockerfile.api` |
| Health check | `/health` |
| Instance type | At least 512 MB RAM for processing jobs |

### Background worker (recommended later)

The pipeline currently runs via FastAPI `BackgroundTasks`. For production scale:

- Run a separate **worker service** with the same Docker image
- Set `CELERY_BROKER_URL` / RQ when worker code lands
- Until then, keep `WEB_CONCURRENCY=2` and monitor long-running `/process` requests

### Environment

Same variables as Railway. Use Render **Secret Files** or env groups for keys.

---

## PostgreSQL — Neon

1. Create a project at [neon.tech](https://neon.tech).
2. Copy the connection string and convert to SQLAlchemy format:

```env
DATABASE_URL=postgresql+psycopg://user:password@ep-xxx.region.aws.neon.tech/neondb?sslmode=require
```

3. Run migrations once (CI job or one-off shell):

```bash
cd apps/api && alembic upgrade head
```

Or rely on `RUN_MIGRATIONS_ON_STARTUP=true` on the API container.

---

## PostgreSQL — Supabase

1. Create a project at [supabase.com](https://supabase.com).
2. Use the **Connection pooling** URI (port 6543) for the API server:

```env
DATABASE_URL=postgresql+psycopg://postgres.[ref]:[password]@aws-0-[region].pooler.supabase.com:6543/postgres
```

3. Enable SSL (required by Supabase).

---

## Redis — Upstash

1. Create a Redis database at [upstash.com](https://upstash.com).
2. Copy the `rediss://` URL:

```env
REDIS_URL=rediss://default:your-password@your-endpoint.upstash.io:6379
```

Used for health checks today; required for rate limiting and future job queues.

---

## Object storage — Cloudflare R2 (future)

Not wired in code yet. Planned approach:

| Variable | Purpose |
|----------|---------|
| `STORAGE_BACKEND=s3` | Switch from local disk |
| `S3_BUCKET` | R2 bucket name |
| `S3_REGION=auto` | R2 uses `auto` |
| `AWS_ACCESS_KEY_ID` | R2 access key |
| `AWS_SECRET_ACCESS_KEY` | R2 secret key |
| `S3_ENDPOINT_URL` | `https://<account_id>.r2.cloudflarestorage.com` |

Until implemented, use a **persistent volume** on Railway/Render or bind mount in Docker.

---

## CI/CD suggestions

### Migrations

Run before or during deploy:

```bash
cd apps/api
alembic upgrade head
```

### Smoke test after deploy

```bash
curl -f https://api.example.com/health
curl -f https://api.example.com/health/db
curl -f https://api.example.com/api/v1/health
```

---

## Troubleshooting

| Symptom | Check |
|---------|-------|
| CORS errors in browser | `CORS_ORIGINS` includes exact frontend origin |
| 503 on `/health/db` | `DATABASE_URL`, network, SSL params |
| Upload fails | `MAX_UPLOAD_SIZE_MB`, disk space on `STORAGE_ROOT` |
| AI returns 503 | `OPENROUTER_API_KEY` or set `AI_MOCK_MODE=true` |
| Frontend can't reach API | `NEXT_PUBLIC_API_BASE_URL` matches public API URL |
| Migrations missing tables | Run `alembic upgrade head`, check logs on startup |

---

## Related docs

- [production-checklist.md](./production-checklist.md)
- [api-contracts.md](./api-contracts.md)
- [security-notes.md](./security-notes.md)
