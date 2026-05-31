# Production Checklist

Use this checklist before deploying Projiverse Project Mentor to production.

See [implementation-roadmap.md](./implementation-roadmap.md) for the full phased plan (test current app first, then implement blockers).  
See [deployment.md](./deployment.md) for platform-specific instructions (Vercel, Railway, Render, Neon, Supabase, Upstash, R2).

---

## 1. Set secrets

- [ ] `DATABASE_URL` — production PostgreSQL (Neon, Supabase, or managed Postgres)
- [ ] `REDIS_URL` — production Redis (Upstash or managed Redis)
- [ ] `OPENROUTER_API_KEY` — LLM provider key (or `AI_MOCK_MODE=true` only for non-prod demos)
- [ ] `ELEVENLABS_API_KEY` — voice provider (or `VOICE_MOCK_MODE=true` if voice disabled)
- [ ] `ADMIN_API_KEY` — required; send as `X-Admin-Key` on admin routes
- [ ] Secrets stored in platform secret manager — **never in git**
- [ ] `NEXT_PUBLIC_API_BASE_URL` set on frontend build (Vercel env vars)

---

## 2. Run migrations

- [ ] Run `alembic upgrade head` from `apps/api/` (CI job or one-off)
- [ ] Or set `RUN_MIGRATIONS_ON_STARTUP=true` on the API container and verify logs
- [ ] Confirm all migrations applied (001–006+)
- [ ] Verify connectivity: `GET /health/db`

---

## 3. Configure CORS

- [ ] Set `APP_ENV=production` and `DEBUG=false`
- [ ] Set `CORS_ORIGINS` to your frontend domain(s) only — no `*` in production
- [ ] Include production URL and custom domain (if any)
- [ ] For Vercel previews, add preview URLs or use a staging environment policy
- [ ] Smoke test: browser request from frontend to API succeeds without CORS error

---

## 4. Configure upload limits

- [ ] Review `MAX_UPLOAD_SIZE_MB` (default 100)
- [ ] Review `MAX_EXTRACTED_FILE_COUNT`, `MAX_EXTRACTED_TOTAL_BYTES`, `MAX_ZIP_COMPRESSION_RATIO`
- [ ] Mount persistent volume at `STORAGE_ROOT` (uploads + voice media)
- [ ] Confirm secret scan runs after upload (`scan_status` on uploads)
- [ ] Test upload with a sample ZIP under the size limit

---

## 5. Configure worker process

- [ ] Set `WEB_CONCURRENCY` (start with `2` on small instances)
- [ ] Document pipeline strategy: inline `BackgroundTasks` vs future Celery/RQ worker
- [ ] Set `PROCESSING_MAX_RETRIES` (default `2`)
- [ ] Test failed job retry: `POST /api/v1/projects/{id}/jobs/{job_id}/retry`
- [ ] Ensure long-running `/process` requests are acceptable for your instance size (or add worker later)

---

## 6. Monitor logs

- [ ] JSON structured logs enabled in production (`APP_ENV=production`)
- [ ] Log aggregation configured (Railway/Render/Vercel logs or Datadog, etc.)
- [ ] Confirm `X-Request-ID` appears in responses for support correlation
- [ ] Confirm `http_request_completed` timing logs in stream
- [ ] Alerts on HTTP 5xx rate and pipeline `pipeline_failed` events
- [ ] Failed jobs log stack traces internally — never exposed to clients

---

## 7. Test upload

- [ ] Create project → upload ZIP → confirm `201` response
- [ ] Verify files indexed: `GET /api/v1/projects/{id}/files`
- [ ] Upload with fake secrets in `.env` — confirm scan/redaction warnings
- [ ] Upload over size limit — confirm `UPLOAD_VALIDATION_ERROR`
- [ ] GitHub import tested if used: `POST /api/v1/projects/{id}/upload/github`

---

## 8. Test AI generation

- [ ] Start processing: `POST /api/v1/projects/{id}/process`
- [ ] Poll status until `completed`: `GET /api/v1/projects/{id}/status`
- [ ] Verify explanations: `GET /api/v1/projects/{id}/explanations`
- [ ] Verify diagrams and glossary load on learn page
- [ ] Test Ask AI: `POST /api/v1/projects/{id}/ask`
- [ ] Test learning roadmap, viva, industry upgrade endpoints
- [ ] If voice enabled, test `POST .../explanations/{id}/voice`
- [ ] If `OPENROUTER_API_KEY` missing, confirm graceful `LLM_NOT_CONFIGURED` / mock behavior

---

## Infrastructure

- [ ] TLS terminated at load balancer or platform edge
- [ ] Database and Redis not publicly exposed without auth
- [ ] `API_PUBLIC_BASE_URL` matches public API URL (media links work)
- [ ] Rate limiting: `RATE_LIMIT_ENABLED=true` when Redis limiter is wired
- [ ] Automated database backups enabled and restore tested
- [ ] Review [security-notes.md](./security-notes.md)

---

## Health probes

| Probe | Path |
|-------|------|
| Liveness | `GET /health` |
| DB readiness | `GET /health/db` |
| Redis readiness | `GET /health/redis` |
| AI readiness | `GET /health/ai` (may be `degraded` if optional) |

---

## Testing before go-live

- [ ] `pytest app/tests` passes on release commit
- [ ] End-to-end: create → upload → process → learn → ask → viva on staging
- [ ] Admin review flow tested with `X-Admin-Key`

---

## Post-deploy (first 24 hours)

- [ ] Monitor error rates and latency
- [ ] Review admin queue for low-confidence AI output
- [ ] Document on-call runbook for pipeline failures and LLM outages

---

## Quick reference — production env template

```env
# Backend
APP_ENV=production
DEBUG=false
DATABASE_URL=postgresql+psycopg://...
REDIS_URL=rediss://...
OPENROUTER_API_KEY=sk-or-v1-...
ELEVENLABS_API_KEY=...
STORAGE_ROOT=/data/storage
MAX_UPLOAD_SIZE_MB=100
AI_MOCK_MODE=false
CORS_ORIGINS=https://your-app.vercel.app
API_PUBLIC_BASE_URL=https://your-api.example.com
ADMIN_API_KEY=...
RUN_MIGRATIONS_ON_STARTUP=true
WEB_CONCURRENCY=2
RATE_LIMIT_ENABLED=true

# Frontend (Vercel)
NEXT_PUBLIC_API_BASE_URL=https://your-api.example.com
```

Do not use placeholder values in production — generate unique secrets for each environment.
