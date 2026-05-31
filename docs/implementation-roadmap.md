# Implementation Roadmap — Local, Production & AI

**Purpose:** Step-by-step checklist to validate the **current** Projiverse Project Mentor application, then implement remaining work for staging and production. Use this document as the master plan — implement phases **after** you finish testing what already ships.

**Status baseline:** Phase 35 architecture review complete. Core upload → analyze → learn → ask flow works. Public multi-tenant launch is **not** ready until auth and job queue ship.

**Related docs:**

- [development-setup.md](./development-setup.md) — day-to-day dev environment
- [deployment.md](./deployment.md) — Docker, Vercel, Railway, env vars
- [production-checklist.md](./production-checklist.md) — go-live checklist
- [solution-architecture-review.md](./solution-architecture-review.md) — gaps and applied fixes
- [e2e-test-plan.md](./e2e-test-plan.md) — student journey tests
- [security-notes.md](./security-notes.md) — security expectations

---

## How to use this document

1. Complete **Phase 0** (test current app) before writing new features.
2. Check off items as you finish them (`[x]`).
3. Do not skip **Phase 2 (Production blockers)** before a public launch.
4. Phases 3–5 can overlap once blockers are in progress.

---

## Current state (what already works)

| Area | Status |
|------|--------|
| ZIP upload + extraction + security (zip-slip, size, compression ratio) | Done |
| Tech stack / structure / code intelligence analyzers | Done |
| Pipeline (inline BackgroundTasks) | Done |
| Explanations (overview, basics, architecture, layers, diagrams, glossary) | Done |
| Viva + industry + learning roadmap (rule-based pipeline steps) | Done |
| Ask Q&A (keyword retrieval + LLM) | Done |
| Admin review (fail-closed in prod, server proxy) | Done |
| Premium UI (dashboard, learn, ask, viva, industry) | Done |
| Docker Compose full stack + healthchecks | Done |
| CI (backend tests, web lint/typecheck, E2E workflow) | Done |
| Authentication + owner-scoped projects | **Not done** |
| Background job queue (Celery/RQ) | **Not done** |
| Rate limiting (Redis enforcement) | **Stub only** |
| Vector RAG (pgvector / embeddings) | **Placeholder** |
| Per-project LLM cost caps | **Not done** |

---

## Phase 0 — Test the current application (do this first)

Validate the existing build end-to-end before implementing anything new.

### 0.1 Local environment

- [ ] Clone repo and install dependencies (`make install` or [development-setup.md](./development-setup.md))
- [ ] Copy env files:
  - [ ] `apps/api/.env.example` → `apps/api/.env`
  - [ ] `apps/web/.env.example` → `apps/web/.env.local`
- [ ] Start infrastructure: `make infra-up` (or full stack: `make stack-up`)
- [ ] Run migrations: `make db-migrate`
- [ ] Confirm API: http://localhost:8000/health
- [ ] Confirm web: http://localhost:3000

### 0.2 Choose AI mode for testing

**Option A — No LLM cost (mock):**

- [ ] Set `AI_MOCK_MODE=true` in `apps/api/.env`
- [ ] Or use E2E stack: `make stack-up-e2e`

**Option B — Real LLM:**

- [ ] Add `OPENROUTER_API_KEY` to `apps/api/.env`
- [ ] Set `AI_MOCK_MODE=false`
- [ ] Confirm `GET /health/ai` returns healthy or degraded with clear message

### 0.3 Manual student journey smoke test

- [ ] Create a project (UI or `POST /api/v1/projects`)
- [ ] Upload sample ZIP (`apps/api/app/tests/fixtures/shop-demo.zip`)
- [ ] Start processing: `POST /api/v1/projects/{id}/process`
- [ ] Poll status until `completed`: `GET /api/v1/projects/{id}/status`
- [ ] **Dashboard** — project appears in list
- [ ] **Overview** — loads from API (not mock-only)
- [ ] **Learn** — overview, basics, architecture, frontend/backend/database sections
- [ ] **Diagrams** — Mermaid renders
- [ ] **Glossary** — terms highlight in prose
- [ ] **Ask** — submit a question, get grounded answer
- [ ] **Viva** — questions and answers load
- [ ] **Industry upgrade** — recommendations load
- [ ] **Learning roadmap** — steps load

### 0.4 Automated tests

- [ ] Backend unit tests: `make test-api`
- [ ] Mock E2E flow: `make test-e2e`
- [ ] Vitest mock expectations: `make test-e2e-mock`
- [ ] Integration tests (Postgres required): `make test-integration`
- [ ] Playwright UI (Docker E2E stack): `make stack-up-e2e` then `make test-playwright`
- [ ] Lint: `make lint`

### 0.5 Failure cases to verify

- [ ] Upload over size limit → clear error
- [ ] ZIP with fake secrets in `.env` → scan warning / redaction
- [ ] API down → dashboard/projects/ask show error states (not silent mock data)
- [ ] Invalid `project_id` → 404, not crash
- [ ] Admin routes without key in production config → rejected (config validation)

### 0.6 Document test results

- [ ] Note environment (OS, Docker, mock vs real LLM)
- [ ] List any bugs found in a GitHub issue or local log
- [ ] Only proceed to Phase 1+ after Phase 0 passes or bugs are triaged

---

## Phase 1 — Local development hardening

Improve day-to-day local reliability (no production deploy yet).

### 1.1 Environment completeness

- [ ] Verify `CORS_ORIGINS=http://localhost:3000` in API `.env`
- [ ] Verify `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000` in web `.env.local`
- [ ] Verify `STORAGE_ROOT` is writable (default `./storage`)
- [ ] Confirm `NEXT_PUBLIC_USE_MOCK_DATA=false` for real API testing
- [ ] Document personal `OPENROUTER_API_KEY` handling (never commit)

### 1.2 Docker full stack

- [ ] `cp .env.docker.example .env.docker`
- [ ] `docker compose --env-file .env.docker up --build`
- [ ] Web waits for healthy API (compose `depends_on`)
- [ ] Uploads persist in `api_storage` volume after restart

### 1.3 Developer workflow

- [ ] `make dev-api` + `make dev-web` works with infra-only Docker
- [ ] Hot reload on API and web changes
- [ ] Alembic: new migrations apply cleanly on fresh DB

### 1.4 Optional local improvements

- [ ] Add seed user script for consistent demo UUID
- [ ] Trim unused mock exports in `lib/mock-data.ts`
- [ ] Consolidate HTTP clients (`lib/api-client.ts` vs `lib/api/http.ts`)

---

## Phase 2 — Production blockers (required before public launch)

These are **P0** items from the architecture review. Do not launch publicly without them.

### 2.1 Authentication

- [ ] Choose strategy: JWT (stateless) or session cookies (Redis-backed)
- [ ] User registration / login API (or OAuth — Google/GitHub for students)
- [ ] Password hashing (bcrypt/argon2) if email/password
- [ ] Frontend: login/register pages, auth context, protected routes
- [ ] Store tokens securely (httpOnly cookies preferred over localStorage)
- [ ] Remove hard dependency on `NEXT_PUBLIC_DEMO_USER_ID` for normal use
- [ ] Keep demo mode optional for workshops (`SEED_ON_STARTUP` / demo flag)

**Backend tasks:**

- [ ] `users` table usage (or extend existing user model)
- [ ] Auth dependency (`get_current_user`) on protected routes
- [ ] Issue and validate JWT/session on each request

**Frontend tasks:**

- [ ] Auth provider + redirect unauthenticated users
- [ ] Attach auth header or cookie on all API calls

### 2.2 Authorization (project-scoped)

- [ ] Enforce `owner_user_id` on **every** route with `{project_id}`:
  - [ ] CRUD projects
  - [ ] Upload / process / status
  - [ ] Files, explanations, diagrams, glossary
  - [ ] Ask, viva, industry, roadmap, chunks
- [ ] Return `403 Forbidden` when user ≠ owner (not `404` unless hiding existence is policy)
- [ ] List projects filtered by authenticated user only
- [ ] Admin routes remain separate (`X-Admin-Key` / server proxy)

**Tests:**

- [ ] User A cannot read User B's project by UUID enumeration
- [ ] Unauthenticated requests rejected on protected routes

### 2.3 Background job queue

Today the pipeline runs in FastAPI `BackgroundTasks` (blocks worker, fragile under load).

- [ ] Choose Celery or RQ (Redis already in stack)
- [ ] Worker process in Docker Compose + production deploy
- [ ] Move pipeline orchestration to worker task
- [ ] API returns honest `202 Accepted` + `job_id`
- [ ] Status polling via existing job/status endpoints
- [ ] Retry logic uses queue redelivery + `PROCESSING_MAX_RETRIES`
- [ ] Dead-letter or admin visibility for permanently failed jobs

**Files likely touched:**

- [ ] `app/services/pipeline/` or equivalent orchestrator
- [ ] `docker-compose.yml` — add `worker` service
- [ ] `deployment.md` — worker scaling notes

### 2.4 Rate limiting

- [ ] Implement Redis token bucket in `app/core/middleware/rate_limit.py`
- [ ] Enable `RATE_LIMIT_ENABLED=true` in production
- [ ] Stricter limits on: upload, `/process`, `/ask`, auth login
- [ ] Return `429` with `Retry-After` header
- [ ] Exempt health checks and internal admin from limits

### 2.5 Object storage (production uploads)

- [ ] Local volume OK for staging; plan for scale:
- [ ] Wire S3-compatible backend (Cloudflare R2 documented in deployment.md)
- [ ] `STORAGE_BACKEND=s3` + bucket credentials via secrets
- [ ] Migrate or document path layout for uploads vs audio

---

## Phase 3 — Production deployment (web stack)

Follow [production-checklist.md](./production-checklist.md) in full. Summary:

### 3.1 Secrets and config

- [ ] `DATABASE_URL` — managed PostgreSQL (Neon, Supabase, etc.)
- [ ] `REDIS_URL` — managed Redis (Upstash, etc.)
- [ ] `OPENROUTER_API_KEY` — or `AI_MOCK_MODE=true` only on demo env
- [ ] `ADMIN_API_KEY` — required when `APP_ENV=production`
- [ ] `ELEVENLABS_API_KEY` — optional; `VOICE_MOCK_MODE=true` if disabled
- [ ] All secrets in platform secret manager — never in git

### 3.2 Backend deploy (Railway / Render / Docker)

- [ ] `APP_ENV=production`, `DEBUG=false`
- [ ] `CORS_ORIGINS` = production frontend URL(s) only
- [ ] `API_PUBLIC_BASE_URL` = public API URL (media links work)
- [ ] `RUN_MIGRATIONS_ON_STARTUP=true` (or CI migration job)
- [ ] `WEB_CONCURRENCY=2` (tune by instance size)
- [ ] Persistent volume or S3 for `STORAGE_ROOT`
- [ ] TLS at platform edge

### 3.3 Frontend deploy (Vercel)

- [ ] Set `NEXT_PUBLIC_API_BASE_URL` at build time
- [ ] Rebuild after any `NEXT_PUBLIC_*` change
- [ ] Preview deployments: CORS policy for preview URLs or separate staging API

### 3.4 Observability

- [ ] JSON structured logs in production
- [ ] Log aggregation (platform logs or Datadog, etc.)
- [ ] `X-Request-ID` in responses for support
- [ ] Alerts on HTTP 5xx and `pipeline_failed` events
- [ ] DB backups + tested restore

### 3.5 Health probes

| Probe | Path |
|-------|------|
| Liveness | `GET /health` |
| DB | `GET /health/db` |
| Redis | `GET /health/redis` |
| AI | `GET /health/ai` |

### 3.6 Pre-launch test on staging

- [ ] Full checklist in [production-checklist.md](./production-checklist.md) sections 7–8
- [ ] End-to-end: create → upload → process → learn → ask → viva
- [ ] Admin review flow with server proxy + `X-Admin-Key`

---

## Phase 4 — LLM production readiness

### 4.1 Cost and reliability

- [ ] Log per call: `project_id`, section type, model, tokens, latency, cost estimate
- [ ] Per-project token budget (configurable cap; stop pipeline or downgrade model when exceeded)
- [ ] Truncate/summarize explanation context before LLM calls (structure, modules, code intelligence)
- [ ] Circuit breaker when OpenRouter is down — graceful UI message, retry later
- [ ] Confirm `LLM_TIMEOUT_SECONDS` and `LLM_MAX_RETRIES` appropriate for production

### 4.2 Model routing

- [ ] `CHEAP_MODEL` for basics and low-risk sections
- [ ] `STANDARD_MODEL` for overview, architecture, layer sections
- [ ] `STRONG_MODEL` sparingly (quality review retry only if needed)
- [ ] Document model choices in `.env.example` and deployment docs

### 4.3 Output quality and safety

- [ ] Pydantic validation on all LLM JSON responses
- [ ] Quality review agent retained for weak sections (already exists)
- [ ] Heuristic: cited file paths must exist in project file index
- [ ] Prompt rule: "Not detected in the uploaded code" when evidence missing
- [ ] Admin queue for low-confidence outputs (already exists — verify in staging)

### 4.4 Prompt template upgrades (align with product spec)

Enhance prompts in `apps/api/app/ai/prompts/` when ready:

| Section | File | Target sections |
|---------|------|-----------------|
| Overview | `overview_prompt.py` | 8-part overview (what, problem, users, features, stack, analogy, viva, industry) |
| Basics | `basics_prompt.py` | Per-concept: meaning, analogy, where in project, example, resource, viva Q |
| Architecture | `architecture_prompt.py` | 12-part architecture (layers, roles, flow, viva, industry, prod improvements) |

- [ ] Update prompt builders to pass `modules`, `relationships`, `code_intelligence` from `ExplanationContext`
- [ ] Ensure JSON output shape unchanged (`simple_explanation`, `viva_explanation`, `industry_explanation`, `content_json`)
- [ ] Add/update tests in `test_explanation_generator.py`

### 4.5 Voice (optional)

- [ ] `ELEVENLABS_API_KEY` in production or keep `VOICE_MOCK_MODE=true`
- [ ] Rate limit voice generation per user/project
- [ ] Confirm audio served only from `/media` audio mount

---

## Phase 5 — RAG and vector search

Today: code chunks persisted; Ask uses **keyword** retrieval. Vector path is stubbed.

### 5.1 Embeddings pipeline

- [ ] After pipeline step `chunks_created`, generate embeddings per chunk
- [ ] Choose embedding model (OpenRouter or dedicated API)
- [ ] Store vectors on `project_code_chunks` (pgvector column) or external Qdrant
- [ ] Backfill job for existing projects

### 5.2 pgvector (recommended first)

- [ ] Enable pgvector extension in PostgreSQL
- [ ] Alembic migration: embedding column + index
- [ ] Wire `VectorRetrieval` in `app/analyzers/qa/retrieval.py`
- [ ] Hybrid retrieval: keyword + vector + score merge

### 5.3 Grounding rules for Ask Q&A

- [ ] Prompt: answer only from retrieved chunks
- [ ] Require file path citations in responses
- [ ] Return "Not found in your uploaded code" when retrieval empty
- [ ] Scope retrieval to authenticated user's project only (after Phase 2)

### 5.4 RAG evaluation

- [ ] Build eval set: 20–50 questions per sample project (shop-demo)
- [ ] Measure: citation accuracy, hallucination rate, latency
- [ ] Gate production RAG on eval thresholds

---

## Phase 6 — Agentic features (future, optional)

Do **not** prioritize before Phases 2–5. Static analysis only — never execute uploaded code.

### 6.1 Safe agent patterns

- [ ] Tool allowlist: list files, read chunk, read metadata — no shell, no git push
- [ ] Max steps and token budget per Ask session
- [ ] Log every tool call for audit
- [ ] User/project scope on all tools

### 6.2 Possible agents (later)

- [ ] **File explainer** — single-file deep dive on demand
- [ ] **Improvement advisor** — extend industry upgrade with LLM + grounded tools
- [ ] **Learning tutor** — Socratic Q&A tied to roadmap step

### 6.3 Streaming UX

- [ ] SSE or WebSocket for Ask responses
- [ ] Progress events during long pipeline (via job queue)

---

## Phase 7 — Test and quality expansion

### 7.1 Backend

- [ ] Expand `@pytest.mark.integration` in CI for all major routes
- [ ] Auth/authz test suite (after Phase 2)
- [ ] Worker integration tests (pipeline via queue)
- [ ] Optional: `pytest-cov` thresholds

### 7.2 Frontend

- [ ] Vitest unit tests for validators, mappers, hooks
- [ ] Playwright: viva, industry, overview pages
- [ ] Playwright: auth flows (after Phase 2)
- [ ] Root `error.tsx` and `loading.tsx`

### 7.3 Refactors (when touching code)

| File | Reason |
|------|--------|
| `project_child_repository.py` | Split by domain |
| `upload_service.py` | Move entity creation to repository |
| `admin_review_service.py` | Move raw SQL to repository |
| `ProjectLayoutClient.tsx` | Fetch real project title from API |

---

## Phase 8 — Post-launch (first 30 days)

- [ ] Monitor error rates, latency, LLM cost per project
- [ ] Review admin queue for bad AI output
- [ ] On-call runbook: pipeline failure, LLM outage, DB restore
- [ ] Wire `ProjectLearningProgress` model to API (table exists, no routes)
- [ ] Consolidate duplicate health endpoints if confusing operators
- [ ] Per-user usage dashboards for college admins (future)

---

## Quick command reference

```bash
# Install
make install

# Infra only
make infra-up

# Full Docker stack
make stack-up

# E2E stack (AI mock)
make stack-up-e2e

# Dev servers
make dev-api
make dev-web

# Tests
make test-api
make test-e2e
make test-e2e-mock
make test-integration
make test-playwright

# Migrations
make db-migrate

# Lint
make lint
```

---

## Environment quick reference

### Local API (`apps/api/.env`)

```env
APP_ENV=development
DEBUG=true
DATABASE_URL=postgresql+psycopg://projiverse:projiverse_dev@localhost:5432/projiverse
REDIS_URL=redis://localhost:6379/0
STORAGE_ROOT=./storage
CORS_ORIGINS=http://localhost:3000
AI_MOCK_MODE=false
# OPENROUTER_API_KEY=sk-or-v1-...
RATE_LIMIT_ENABLED=false
```

### Local web (`apps/web/.env.local`)

```env
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
NEXT_PUBLIC_USE_MOCK_DATA=false
NEXT_PUBLIC_DEMO_USER_ID=11111111-1111-4111-8111-111111111111
```

### Production (minimum)

```env
APP_ENV=production
DEBUG=false
DATABASE_URL=postgresql+psycopg://...
REDIS_URL=rediss://...
OPENROUTER_API_KEY=sk-or-v1-...
ADMIN_API_KEY=...
STORAGE_ROOT=/data/storage
CORS_ORIGINS=https://your-app.vercel.app
API_PUBLIC_BASE_URL=https://api.yourdomain.com
AI_MOCK_MODE=false
RATE_LIMIT_ENABLED=true
RUN_MIGRATIONS_ON_STARTUP=true
WEB_CONCURRENCY=2
```

---

## Implementation priority summary

| Priority | Phase | Theme | Block public launch? |
|----------|-------|-------|----------------------|
| **Now** | 0 | Test current application | — |
| P1 | 1 | Local hardening | No |
| **P0** | 2 | Auth, authz, job queue, rate limits | **Yes** |
| P1 | 3 | Production deploy + observability | Yes (with Phase 2) |
| P2 | 4 | LLM cost, quality, prompt upgrades | Recommended |
| P2 | 5 | Vector RAG | Recommended for Ask quality |
| P3 | 6 | Agentic features | No |
| P2 | 7 | Test expansion | Recommended |
| P3 | 8 | Post-launch ops | No |

---

## Decision log (fill as you implement)

| Date | Decision | Rationale |
|------|----------|-----------|
| | Auth: JWT vs session | |
| | Job queue: Celery vs RQ | |
| | Vector store: pgvector vs Qdrant | |
| | Object storage: volume vs R2 | |
| | Hosting: API on ___ , web on ___ | |

---

*Last updated: Phase 35+. Revisit after Phase 0 testing is complete.*
