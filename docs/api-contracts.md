# Projiverse Project Mentor — API Contracts

This document describes the **Project Mentor AI backend HTTP API** as implemented today. It is intended for **frontend and backend developers** integrating against the service.

| Item | Value |
|------|-------|
| Base URL (local) | `http://localhost:8000` |
| Versioned API prefix | `/api/v1` |
| OpenAPI (dev only) | `/docs`, `/redoc` when `DEBUG=true` |
| Content type (JSON) | `application/json` |
| Generated media | `/api/v1/media/{path}` |

All versioned endpoints below are relative to **`/api/v1`**.

---

## 1. Authentication assumptions

### Student / project APIs (current phase)

There is **no end-user JWT or session auth** on project-facing routes yet.

- Clients pass **`owner_user_id`** (UUID) when creating a project.
- The frontend demo uses a fixed demo user ID (`NEXT_PUBLIC_DEMO_USER_ID`).
- **Authorization is not enforced** on project routes in the current phase — any client that knows a `project_id` can call project endpoints.
- Treat this as **development/demo behavior**. Production should add user-scoped auth before public launch.

### Admin review APIs

Admin routes live under `/api/v1/admin/projects`.

| Setting | Header | Behavior |
|---------|--------|----------|
| `ADMIN_API_KEY` **unset** | — | Admin routes are **open** (development only) |
| `ADMIN_API_KEY` **set** | `X-Admin-Key: <ADMIN_API_KEY>` | Required on every admin request |

Failed admin auth returns **422** with code `ADMIN_ACCESS_DENIED`.

### Service-to-service / outbound

- LLM calls use `OPENROUTER_API_KEY` (server-side only).
- Voice uses `ELEVENLABS_API_KEY` (server-side only).
- GitHub import optionally uses `GITHUB_TOKEN` (server-side only).

These secrets are **never** returned to clients.

### Recommended request headers

| Header | Required | Notes |
|--------|----------|-------|
| `Content-Type: application/json` | For JSON bodies | Omit for multipart upload |
| `Accept: application/json` | Recommended | |
| `X-Request-ID` | Optional | Echoed back if provided; otherwise generated |
| `X-Admin-Key` | Admin only | When `ADMIN_API_KEY` is configured |

### Response headers

| Header | Description |
|--------|-------------|
| `X-Request-ID` | Correlation ID for logs and support |
| `X-Response-Time-Ms` | Server processing time in milliseconds |

---

## 2. Standard response format

Every successful JSON response uses the same envelope:

```json
{
  "success": true,
  "data": { },
  "message": "Human-readable success message"
}
```

| Field | Type | Description |
|-------|------|-------------|
| `success` | `boolean` | Always `true` on success |
| `data` | `object \| array` | Endpoint-specific payload |
| `message` | `string` | Short status message (may be empty) |

### Paginated responses

List endpoints wrap items in `data.items` with pagination metadata:

```json
{
  "success": true,
  "data": {
    "items": [ ],
    "pagination": {
      "page": 1,
      "page_size": 20,
      "total": 42,
      "total_pages": 3
    }
  },
  "message": "Projects retrieved successfully"
}
```

**Query parameters (all paginated lists):**

| Param | Type | Default | Max |
|-------|------|---------|-----|
| `page` | integer ≥ 1 | `1` | — |
| `page_size` | integer | `20` (`DEFAULT_PAGE_SIZE`) | `100` (`MAX_PAGE_SIZE`) |

---

## 3. Error response format

Failed requests return:

```json
{
  "success": false,
  "error": {
    "code": "PROJECT_NOT_FOUND",
    "message": "Project not found.",
    "details": { }
  }
}
```

| Field | Type | Description |
|-------|------|-------------|
| `success` | `boolean` | Always `false` |
| `error.code` | `string` | Stable machine-readable code |
| `error.message` | `string` | Safe user-facing message |
| `error.details` | `object \| null` | Optional structured context (never includes secrets) |

Validation errors (`422`) include Pydantic errors in `details.errors`.

---

## 4. Project APIs

**Tag:** `projects`  
**Prefix:** `/projects`

| Method | Path | Status | Description |
|--------|------|--------|-------------|
| `POST` | `/projects` | `201` | Create project |
| `GET` | `/projects` | `200` | List projects (paginated) |
| `GET` | `/projects/{project_id}` | `200` | Get project by ID |
| `DELETE` | `/projects/{project_id}` | `200` | Delete project (cascade) |
| `GET` | `/projects/{project_id}/files` | `200` | List indexed files (paginated) |
| `GET` | `/projects/{project_id}/modules` | `200` | List detected modules (paginated) |

### Create project

**Request**

```http
POST /api/v1/projects
Content-Type: application/json
```

```json
{
  "owner_user_id": "11111111-1111-4111-8111-111111111111",
  "title": "Smart Shop Project",
  "description": "College e-commerce demo",
  "source_type": "zip",
  "status": "draft"
}
```

`source_type`: `zip` | `github` | `internal`  
`status`: `draft` | `uploaded` | `processing` | `completed` | `failed`

**Response `201`**

```json
{
  "success": true,
  "data": {
    "id": "22222222-2222-4222-8222-222222222222",
    "owner_user_id": "11111111-1111-4111-8111-111111111111",
    "title": "Smart Shop Project",
    "description": "College e-commerce demo",
    "source_type": "zip",
    "status": "draft",
    "review_status": "pending",
    "tech_stack_summary": null,
    "created_at": "2026-05-30T10:00:00Z",
    "updated_at": "2026-05-30T10:00:00Z"
  },
  "message": "Project created successfully"
}
```

### List projects

**Query:** `status` (optional) — filter by `ProjectStatus`

```http
GET /api/v1/projects?page=1&page_size=20&status=completed
```

---

## 5. Upload APIs

**Tag:** `uploads`  
**Prefix:** `/projects/{project_id}`

| Method | Path | Status | Description |
|--------|------|--------|-------------|
| `POST` | `/projects/{project_id}/upload/zip` | `201` | Upload ZIP archive |
| `POST` | `/projects/{project_id}/upload/github` | `201` | Import from public GitHub URL |

### ZIP upload

**Request:** `multipart/form-data`

| Field | Type | Required |
|-------|------|----------|
| `file` | ZIP file | Yes |

```http
POST /api/v1/projects/{project_id}/upload/zip
Content-Type: multipart/form-data
```

**Limits (configurable via env):**

- Max upload size: `MAX_UPLOAD_SIZE_MB` (default 100 MB)
- ZIP-only (extension, content-type, magic bytes)
- ZipSlip protection, dangerous file blocking, secret scanning

**Response `201`**

```json
{
  "success": true,
  "data": {
    "project_id": "22222222-2222-4222-8222-222222222222",
    "upload_id": "33333333-3333-4333-8333-333333333333",
    "total_files_detected": 128,
    "ignored_files_count": 14,
    "scan_status": "clean",
    "secrets_detected_count": 0,
    "secrets_redacted_count": 0,
    "dangerous_files_count": 0,
    "next_step": "analysis"
  },
  "message": "ZIP uploaded and extracted successfully"
}
```

`scan_status`: `pending` | `scanning` | `clean` | `flagged` | `failed`

---

## 6. GitHub import APIs

Same response shape as ZIP upload (`GitHubImportResponse`).

**Request**

```http
POST /api/v1/projects/{project_id}/upload/github
Content-Type: application/json
```

```json
{
  "repo_url": "https://github.com/user/repo"
}
```

**Behavior**

- Public repositories only (private repos require future `GITHUB_TOKEN` support)
- Same extraction, ignore rules, and security scan as ZIP upload
- Max repo size: `MAX_GITHUB_REPO_SIZE_MB` (default 100 MB)

**Common errors:** `INVALID_GITHUB_URL`, `REPOSITORY_NOT_FOUND`, `REPOSITORY_TOO_LARGE`, `IMPORT_FAILED`

---

## 7. Processing APIs

**Tag:** `processing`  
**Prefix:** `/projects/{project_id}`

| Method | Path | Status | Description |
|--------|------|--------|-------------|
| `POST` | `/projects/{project_id}/process` | `202` | Start full pipeline (background) |
| `GET` | `/projects/{project_id}/status` | `200` | Project + latest job status |
| `POST` | `/projects/{project_id}/jobs/{job_id}/retry` | `202` | Retry failed job |

### Start processing

**Query:** `force=false` — re-run even if already completed

```http
POST /api/v1/projects/{project_id}/process?force=false
```

**Response `202`**

```json
{
  "success": true,
  "data": {
    "project_id": "22222222-2222-4222-8222-222222222222",
    "job_id": "44444444-4444-4444-8444-444444444444",
    "status": "running",
    "message": "Project processing started",
    "already_running": false,
    "progress_percentage": 5,
    "current_step": "upload_validated",
    "retry_count": 0
  },
  "message": "Project processing started"
}
```

### Pipeline steps (reference)

| Step key | Progress % |
|----------|------------|
| `upload_validated` | 5 |
| `files_inventoried` | 15 |
| `tech_stack_detected` | 25 |
| `structure_analyzed` | 40 |
| `code_intelligence_completed` | 55 |
| `chunks_created` | 65 |
| `explanations_generated` | 80 |
| `learning_roadmap_generated` | 85 |
| `viva_prep_generated` | 87 |
| `industry_upgrade_generated` | 88 |
| `diagrams_generated` | 90 |
| `glossary_generated` | 95 |
| `completed` | 100 |

`job status`: `queued` | `running` | `completed` | `failed` | `retry`

### Get status

```http
GET /api/v1/projects/{project_id}/status
```

```json
{
  "success": true,
  "data": {
    "project_id": "22222222-2222-4222-8222-222222222222",
    "status": "processing",
    "latest_job": {
      "id": "44444444-4444-4444-8444-444444444444",
      "project_id": "22222222-2222-4222-8222-222222222222",
      "job_type": "full_pipeline",
      "status": "running",
      "current_step": "explanations_generated",
      "progress_percentage": 80,
      "error_message": null,
      "failure_code": null,
      "retry_count": 0,
      "started_at": "2026-05-30T10:05:00Z",
      "completed_at": null,
      "created_at": "2026-05-30T10:04:00Z",
      "updated_at": "2026-05-30T10:05:00Z"
    }
  },
  "message": "Project status retrieved successfully"
}
```

---

## 8. Explanation APIs

**Tag:** `explanations`  
**Prefix:** `/projects/{project_id}`

| Method | Path | Status | Description |
|--------|------|--------|-------------|
| `POST` | `/projects/{project_id}/generate-explanations` | `202` | Generate all explanation sections |
| `GET` | `/projects/{project_id}/explanations` | `200` | List explanations (paginated) |

### Explanation section types

`overview`, `basics`, `architecture`, `structure`, `frontend`, `backend`, `database`, `ai`, `api_flow`, `code_flow`, `viva`, `industry`, `learning_roadmap`

### List explanations

```http
GET /api/v1/projects/{project_id}/explanations?page=1&page_size=50
```

**Response item shape**

```json
{
  "id": "55555555-5555-4555-8555-555555555555",
  "project_id": "22222222-2222-4222-8222-222222222222",
  "section_type": "overview",
  "title": "Project Overview",
  "simple_explanation": "This project is a shop app...",
  "viva_explanation": "In viva, say it solves...",
  "industry_explanation": "For industry, add validation...",
  "content_json": {
    "bullet_points": ["Feature A", "Feature B"],
    "file_references": ["frontend/App.tsx"],
    "quality_score": 0.82
  },
  "display_order": 1,
  "review_status": "pending",
  "ai_confidence": 0.85,
  "created_at": "2026-05-30T10:10:00Z",
  "updated_at": "2026-05-30T10:10:00Z"
}
```

Dedicated structured content is also available via feature-specific endpoints (see §17).

---

## 9. Diagram APIs

**Tag:** `diagrams`

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/projects/{project_id}/diagrams` | Get Mermaid diagrams |

**Query:** `refresh=false` — regenerate from analysis when `true`

**Diagram types:** `architecture`, `sequence`, `database`, `module`, `api_flow`

```json
{
  "success": true,
  "data": {
    "project_id": "22222222-2222-4222-8222-222222222222",
    "diagrams": [
      {
        "id": "...",
        "project_id": "...",
        "diagram_type": "architecture",
        "title": "System Architecture",
        "mermaid_code": "flowchart TD\n  A[Frontend] --> B[API]",
        "explanation": "Shows how UI connects to backend.",
        "created_at": "2026-05-30T10:12:00Z"
      }
    ],
    "total": 5,
    "from_cache": true
  },
  "message": "Project diagrams retrieved successfully"
}
```

---

## 10. Glossary APIs

**Tag:** `glossary`

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/projects/{project_id}/glossary` | Project glossary terms |
| `GET` | `/projects/{project_id}/highlight-terms` | Terms matched in a section |

### Glossary

**Query:** `refresh=false`

```json
{
  "success": true,
  "data": {
    "project_id": "22222222-2222-4222-8222-222222222222",
    "terms": [
      {
        "id": "...",
        "project_id": "...",
        "term": "REST API",
        "simple_meaning": "A way for apps to talk over HTTP",
        "technical_meaning": "Representational state transfer...",
        "used_where_in_project": "backend/routes.py",
        "example": "GET /api/items",
        "resource_url": "https://developer.mozilla.org/...",
        "difficulty_level": "beginner",
        "created_at": "2026-05-30T10:13:00Z"
      }
    ],
    "total": 24,
    "from_cache": true
  },
  "message": "Glossary retrieved successfully"
}
```

### Highlight terms

**Query:** `section_id` (UUID, required) — explanation section ID

```http
GET /api/v1/projects/{project_id}/highlight-terms?section_id={explanation_id}
```

---

## 11. Ask AI APIs

**Tag:** `qa`

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/projects/{project_id}/ask` | Ask a project question |
| `GET` | `/projects/{project_id}/suggested-questions` | Starter questions |

### Ask question

```http
POST /api/v1/projects/{project_id}/ask
Content-Type: application/json
```

```json
{
  "question": "How does login work in this project?",
  "answer_level": "beginner",
  "include_code_references": true
}
```

`answer_level`: `beginner` | `viva` | `industry`

**Response**

```json
{
  "success": true,
  "data": {
    "question_id": "66666666-6666-4666-8666-666666666666",
    "answer": "Login starts when the user submits credentials...",
    "simple_summary": "JWT is issued after password check.",
    "related_files": [
      {
        "path": "backend/auth/routes.py",
        "role": "backend",
        "language": "python",
        "relevance": "login handler"
      }
    ],
    "related_terms": ["JWT", "Authentication"],
    "suggested_followup_questions": [
      "Where is the token stored on the frontend?"
    ],
    "viva_tip": "Mention both login endpoint and middleware.",
    "industry_note": "Add refresh token rotation in production.",
    "answer_level": "beginner",
    "context_notes": null
  },
  "message": "Question answered successfully"
}
```

**Context sources:** explanations, file metadata, modules, API endpoints, DB entities, code chunks, glossary.

---

## 12. Voice APIs

**Tag:** `voice`

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/projects/{project_id}/explanations/{explanation_id}/voice` | Generate or fetch cached audio |

**Request**

```json
{
  "voice_provider": "elevenlabs",
  "voice_model": "default",
  "language": "en",
  "voice_style": "mentor"
}
```

`voice_style`: influences script tone (`mentor`, `viva`, `industry`, etc.)

**Response**

```json
{
  "success": true,
  "data": {
    "id": "...",
    "project_id": "...",
    "explanation_id": "...",
    "voice_provider": "elevenlabs",
    "voice_model": "default",
    "language": "en",
    "script_text": "Let's walk through the project overview...",
    "audio_url": "http://localhost:8000/api/v1/media/voice/....mp3",
    "duration_seconds": 42.5,
    "from_cache": false,
    "created_at": "2026-05-30T10:20:00Z"
  },
  "message": "Voice explanation generated successfully"
}
```

**Notes**

- Requires `ELEVENLABS_API_KEY` or `VOICE_MOCK_MODE=true`
- Audio is cached per `(explanation_id, language, voice_model)`
- Not invoked during the processing pipeline

---

## 13. Admin review APIs

**Tag:** `admin`  
**Prefix:** `/admin/projects`  
**Auth:** `X-Admin-Key` when `ADMIN_API_KEY` is set

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/admin/projects` | List projects for review |
| `GET` | `/admin/projects/{project_id}/review` | Full review payload |
| `POST` | `/admin/projects/{project_id}/approve` | Approve project |
| `POST` | `/admin/projects/{project_id}/needs-changes` | Mark needs changes |
| `POST` | `/admin/projects/{project_id}/explanations/{explanation_id}/approve` | Approve section |
| `POST` | `/admin/projects/{project_id}/explanations/{explanation_id}/needs-changes` | Flag section |
| `PATCH` | `/admin/projects/{project_id}/explanations/{explanation_id}` | Manual edit |
| `POST` | `/admin/projects/{project_id}/explanations/{explanation_id}/regenerate` | Regenerate section |
| `POST` | `/admin/projects/{project_id}/glossary/{term_id}/hide` | Hide glossary term |

**List filters:** `status`, `review_status`, `tech_stack` (keyword)

**Admin explanation fields** include quality metadata: `quality_badge`, `quality_score`, `quality_notes`, `low_confidence`.

---

## 14. Example requests and responses

### End-to-end student flow

```text
1. POST   /api/v1/projects                          → create project
2. POST   /api/v1/projects/{id}/upload/zip           → upload source
3. POST   /api/v1/projects/{id}/process              → start analysis
4. GET    /api/v1/projects/{id}/status             → poll until completed
5. GET    /api/v1/projects/{id}/explanations         → learn content
6. GET    /api/v1/projects/{id}/learning-roadmap   → guided path
7. GET    /api/v1/projects/{id}/viva               → viva prep
8. GET    /api/v1/projects/{id}/industry-upgrade   → upgrade advisor
9. POST   /api/v1/projects/{id}/ask                → Q&A
```

### Analysis-only refresh

```http
GET /api/v1/projects/{project_id}/tech-stack?refresh=true
GET /api/v1/projects/{project_id}/structure?refresh=true
GET /api/v1/projects/{project_id}/code-intelligence?refresh=true
GET /api/v1/projects/{project_id}/chunks?refresh=true
```

### Health checks

| Path | Scope |
|------|-------|
| `GET /health` | Root liveness |
| `GET /health/db` | PostgreSQL |
| `GET /health/redis` | Redis |
| `GET /health/ai` | LLM provider / mock mode |
| `GET /api/v1/health` | Versioned liveness |
| `GET /api/v1/health/db` | Versioned DB check |
| `GET /api/v1/health/redis` | Versioned Redis check |
| `GET /api/v1/health/ai` | Versioned AI check |

Dependency failures return **503** with `HEALTH_CHECK_FAILED`.

### Error example — project not found

```http
GET /api/v1/projects/00000000-0000-4000-8000-000000000000
```

```json
{
  "success": false,
  "error": {
    "code": "PROJECT_NOT_FOUND",
    "message": "Project not found.",
    "details": null
  }
}
```

HTTP status: **404**

### Validation error example

```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Request validation failed",
    "details": {
      "errors": [
        {
          "type": "string_too_short",
          "loc": ["body", "question"],
          "msg": "String should have at least 3 characters"
        }
      ]
    }
  }
}
```

HTTP status: **422**

---

## 15. Error codes

| Code | HTTP | When |
|------|------|------|
| `INTERNAL_ERROR` | 500 | Unhandled server error |
| `NOT_FOUND` | 404 | Generic not found |
| `PROJECT_NOT_FOUND` | 404 | Project UUID unknown |
| `USER_NOT_FOUND` | 404 | User UUID unknown |
| `EXPLANATION_NOT_FOUND` | 404 | Explanation section unknown |
| `REPOSITORY_NOT_FOUND` | 404 | GitHub repo not found/private |
| `VALIDATION_ERROR` | 422 | Request body/query invalid |
| `ADMIN_ACCESS_DENIED` | 422 | Missing/invalid `X-Admin-Key` |
| `CONFLICT` | 409 | Generic state conflict |
| `PROJECT_NOT_UPLOADABLE` | 409 | Upload rejected for project state |
| `PROJECT_PROCESSING_IN_PROGRESS` | 409 | Duplicate process request |
| `UPLOAD_VALIDATION_ERROR` | 400 | Invalid upload |
| `ZIP_EXTRACTION_ERROR` | 400 | Archive extraction failed |
| `ZIP_CORRUPTED` | 400 | Corrupt ZIP |
| `ZIP_SLIP_DETECTED` | 400 | Unsafe ZIP paths |
| `INVALID_GITHUB_URL` | 400 | Malformed repo URL |
| `PIPELINE_VALIDATION_ERROR` | 400 | Processing prerequisites missing |
| `REPOSITORY_TOO_LARGE` | 413 | GitHub repo exceeds limit |
| `GIT_IMPORT_ERROR` | 502 | GitHub import failed |
| `IMPORT_FAILED` | 502 | Import subprocess error |
| `ANALYSIS_ERROR` | 500 | Analysis step failed |
| `PROCESSING_JOB_ERROR` | 500 | Pipeline job failed |
| `LLM_PROVIDER_ERROR` | 502 | LLM upstream error |
| `LLM_GATEWAY_ERROR` | 502 | LLM gateway failure |
| `LLM_NOT_CONFIGURED` | 503 | No API key / mock disabled |
| `VOICE_NOT_CONFIGURED` | 503 | ElevenLabs not configured |
| `VOICE_PROVIDER_ERROR` | 502 | Voice synthesis failed |
| `HEALTH_CHECK_FAILED` | 503 | Dependency unhealthy |
| `RATE_LIMIT_EXCEEDED` | 429 | Rate limit (when enabled) |
| `HTTP_{status}` | * | Starlette HTTP exceptions |

---

## 16. Rate limit notes

| Setting | Default | Description |
|---------|---------|-------------|
| `RATE_LIMIT_ENABLED` | `false` | Master switch |
| `RATE_LIMIT_PER_MINUTE` | `60` | Target limit per client |

**Current behavior:** middleware is wired but uses a **placeholder** — no requests are blocked unless Redis sliding-window logic is implemented.

When enabled, exceeded limits return:

```json
{
  "success": false,
  "error": {
    "code": "RATE_LIMIT_EXCEEDED",
    "message": "Too many requests. Please try again later.",
    "details": null
  }
}
```

HTTP status: **429**

**Recommended production approach:** Redis token bucket keyed by IP + user ID, stricter limits on `/ask`, `/process`, and upload endpoints.

---

## 17. Feature APIs (learning, viva, industry)

These endpoints serve structured content stored in `project_explanations.content_json`.

### Learning roadmap

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/projects/{project_id}/learning-roadmap` | Get guided learning path |

Auto-generates on first request if missing.

### Viva preparation

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/projects/{project_id}/viva` | Get viva Q&A |
| `POST` | `/projects/{project_id}/viva/generate` | Regenerate viva prep |

### Industry upgrade advisor

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/projects/{project_id}/industry-upgrade` | Get maturity + improvements |
| `POST` | `/projects/{project_id}/industry-upgrade/generate` | Regenerate advisor |

### Static analysis (also used by pipeline)

| Method | Path | Query |
|--------|------|-------|
| `GET` | `/projects/{project_id}/tech-stack` | `refresh` |
| `GET` | `/projects/{project_id}/structure` | `refresh` |
| `GET` | `/projects/{project_id}/code-intelligence` | `refresh` |
| `GET` | `/projects/{project_id}/chunks` | `refresh` |

---

## 18. Future API extensions

Planned or partially scaffolded — **not fully implemented** unless noted above.

| Area | Planned extension |
|------|-------------------|
| **Authentication** | JWT/session auth, project ownership enforcement, role-based access |
| **Users** | Registration, profile, `GET /users/me` |
| **Progress sync** | `project_learning_progress` table — roadmap/viva progress API |
| **GitHub** | Private repo import via `GITHUB_TOKEN` |
| **Vector search** | Embeddings + semantic chunk retrieval (`VECTOR_STORE`, `EMBEDDING_MODEL`) |
| **Background workers** | Celery/RQ for pipeline instead of FastAPI `BackgroundTasks` |
| **Object storage** | S3-compatible backend for uploads and media |
| **Webhooks** | `POST /webhooks/processing-complete` for async clients |
| **Batch admin** | Bulk approve, export review reports |
| **Voice** | Student voice-answer practice, streaming TTS |
| **Rate limiting** | Redis-backed per-route limits |
| **OpenAPI** | Published schema artifact in CI for frontend code generation |
| **Versioning** | `/api/v2` when breaking changes are introduced |

When adding endpoints:

1. Use the standard `ApiResponse` / `ApiErrorResponse` envelopes.
2. Add stable `error.code` values in `app/core/exceptions.py`.
3. Document new routes in this file and OpenAPI tags.
4. Prefer `202 Accepted` for long-running operations with job polling via `/status`.

---

## Quick reference — all versioned routes

```text
# Health
GET    /api/v1/health
GET    /api/v1/health/db
GET    /api/v1/health/redis
GET    /api/v1/health/ai

# Projects
POST   /api/v1/projects
GET    /api/v1/projects
GET    /api/v1/projects/{project_id}
DELETE /api/v1/projects/{project_id}
GET    /api/v1/projects/{project_id}/files
GET    /api/v1/projects/{project_id}/modules

# Upload / GitHub
POST   /api/v1/projects/{project_id}/upload/zip
POST   /api/v1/projects/{project_id}/upload/github

# Processing
POST   /api/v1/projects/{project_id}/process
GET    /api/v1/projects/{project_id}/status
POST   /api/v1/projects/{project_id}/jobs/{job_id}/retry

# Analysis
GET    /api/v1/projects/{project_id}/tech-stack
GET    /api/v1/projects/{project_id}/structure
GET    /api/v1/projects/{project_id}/code-intelligence
GET    /api/v1/projects/{project_id}/chunks

# Explanations
POST   /api/v1/projects/{project_id}/generate-explanations
GET    /api/v1/projects/{project_id}/explanations

# Diagrams & glossary
GET    /api/v1/projects/{project_id}/diagrams
GET    /api/v1/projects/{project_id}/glossary
GET    /api/v1/projects/{project_id}/highlight-terms

# Q&A & voice
POST   /api/v1/projects/{project_id}/ask
GET    /api/v1/projects/{project_id}/suggested-questions
POST   /api/v1/projects/{project_id}/explanations/{explanation_id}/voice

# Learning features
GET    /api/v1/projects/{project_id}/learning-roadmap
GET    /api/v1/projects/{project_id}/viva
POST   /api/v1/projects/{project_id}/viva/generate
GET    /api/v1/projects/{project_id}/industry-upgrade
POST   /api/v1/projects/{project_id}/industry-upgrade/generate

# Admin
GET    /api/v1/admin/projects
GET    /api/v1/admin/projects/{project_id}/review
POST   /api/v1/admin/projects/{project_id}/approve
POST   /api/v1/admin/projects/{project_id}/needs-changes
POST   /api/v1/admin/projects/{project_id}/explanations/{explanation_id}/approve
POST   /api/v1/admin/projects/{project_id}/explanations/{explanation_id}/needs-changes
PATCH  /api/v1/admin/projects/{project_id}/explanations/{explanation_id}
POST   /api/v1/admin/projects/{project_id}/explanations/{explanation_id}/regenerate
POST   /api/v1/admin/projects/{project_id}/glossary/{term_id}/hide

# Static media
GET    /api/v1/media/{path}
```

---

*Last updated: Phase 31 — generated from the live FastAPI route modules in `apps/api/app/api/routes/`.*
