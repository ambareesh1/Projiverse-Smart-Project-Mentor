# End-to-End Test Plan — Project Mentor AI

This document describes the **canonical student journey** for a React + FastAPI + PostgreSQL college project, including automated backend tests, frontend Playwright plan, sample fixtures, expected outputs, and failure scenarios.

---

## Scenario summary

| Actor | Action |
|-------|--------|
| Student | Uploads a full-stack college project ZIP |
| System | Extracts, analyzes, generates learning content |
| Student | Opens Learn page, reads sections, asks AI a question |

**Sample fixture:** `apps/api/app/tests/fixtures/sample_react_fastapi_project.py`  
**Backend tests:** `apps/api/app/tests/test_e2e_student_flow.py`  
**Playwright spec (skeleton):** `apps/web/e2e/student-flow.spec.ts`

Run backend E2E tests:

```bash
cd apps/api
pytest app/tests/test_e2e_student_flow.py -v
```

---

## Sample project fixture

### Layout

```text
shop-demo.zip
├── README.md
├── .env.example
├── frontend/
│   ├── package.json          # react, react-dom, typescript
│   └── src/App.tsx           # fetch(".../api/v1/items")
├── backend/
│   ├── requirements.txt      # fastapi, psycopg, ...
│   └── app/
│       ├── main.py
│       ├── routes/items.py
│       └── models/item.py
└── database/migrations/001_init.sql
```

### Helper functions

| Function | Purpose |
|----------|---------|
| `build_project_zip()` | In-memory ZIP bytes for upload tests |
| `write_project_tree(root)` | Materialize files on disk for analyzers |
| `build_project_zip(FRONTEND_ONLY_FILES)` | Missing-backend failure variant |

### Stable test IDs

| Constant | Value |
|----------|-------|
| `E2E_USER_ID` | `11111111-1111-4111-8111-111111111111` |
| `E2E_PROJECT_TITLE` | `Shop Mentor Demo` |

---

## Happy path — step by step

### 1. Student creates project

**Request**

```http
POST /api/v1/projects
Content-Type: application/json

{
  "owner_user_id": "11111111-1111-4111-8111-111111111111",
  "title": "Shop Mentor Demo",
  "source_type": "zip"
}
```

**Expected**

- HTTP `201`
- `data.status` = `draft`
- `data.id` = UUID

---

### 2. Student uploads ZIP

**Request**

```http
POST /api/v1/projects/{project_id}/upload/zip
Content-Type: multipart/form-data
```

**Expected**

- HTTP `201`
- `data.total_files_detected` ≥ 8
- `data.scan_status` = `clean` (no secrets in sample)
- `data.next_step` = `analysis`

---

### 3. Backend extracts files safely

**Verified by:** `TestSampleProjectAnalysis.test_safe_zip_extraction`

- ZipSlip paths rejected
- Ignored dirs skipped (`node_modules`, `.git`, …)
- Text source files extracted under `STORAGE_ROOT`

---

### 4–6. Tech stack detection

**Verified by:** `test_detects_react_fastapi_postgresql`

| Layer | Expected |
|-------|----------|
| Frontend | React, TypeScript |
| Backend | FastAPI, Python |
| Database | PostgreSQL (from `psycopg` + `.env.example` + SQL migration) |

---

### 7. File inventory

**Verified by:** `test_file_inventory`

- Indexed paths include `frontend/src/App.tsx`, `backend/app/routes/items.py`
- Languages: `typescript`, `python`
- Line counts populated for text files

---

### 8. Modules detected

**Verified by:** `test_detects_frontend_backend_modules`

- Module types include `frontend` and `backend`

---

### 9–11. Processing pipeline outputs

**Trigger**

```http
POST /api/v1/projects/{project_id}/process
```

**Pipeline steps (in order)**

| Step | Output |
|------|--------|
| `tech_stack_detected` | Stack summary on project |
| `structure_analyzed` | Folder tree + structure section |
| `code_intelligence_completed` | API endpoints, models, relationships |
| `chunks_created` | RAG code chunks |
| `explanations_generated` | Learn sections in DB |
| `learning_roadmap_generated` | Guided path |
| `viva_prep_generated` | Viva Q&A |
| `industry_upgrade_generated` | Maturity advisor |
| `diagrams_generated` | Mermaid diagrams |
| `glossary_generated` | Glossary terms |

**Verified by:** `TestPipelineGenerationSteps`

Poll until complete:

```http
GET /api/v1/projects/{project_id}/status
```

Expected: `data.status` = `completed`, `latest_job.current_step` = `completed`

---

### 12–13. Student opens learning page

**Frontend route:** `/projects/{projectId}/learn`

**API backing the page**

```http
GET /api/v1/projects/{project_id}/explanations?page_size=50
GET /api/v1/projects/{project_id}/learning-roadmap
GET /api/v1/projects/{project_id}/diagrams
GET /api/v1/projects/{project_id}/glossary
```

**Expected learn sections (minimum)**

| Section | `section_type` |
|---------|----------------|
| Overview | `overview` |
| Basics | `basics` |
| Architecture | `architecture` |
| Structure | `structure` |
| Frontend | `frontend` |
| Backend | `backend` |
| Database | `database` |
| Viva Prep | `viva` (also on `/viva` route) |

Each explanation row includes:

- `simple_explanation` (beginner text)
- Optional `viva_explanation`, `industry_explanation`
- `content_json` with bullets, file references, quality metadata

---

### 14–15. Student asks AI

**Question**

```text
Explain how frontend talks to backend
```

**Request**

```http
POST /api/v1/projects/{project_id}/ask
Content-Type: application/json

{
  "question": "Explain how frontend talks to backend",
  "answer_level": "beginner",
  "include_code_references": true
}
```

**Expected response shape**

```json
{
  "success": true,
  "data": {
    "answer": "The React frontend ... fetch() ... FastAPI backend ...",
    "simple_summary": "Frontend fetch calls backend REST API.",
    "related_files": [
      { "path": "frontend/src/App.tsx", "role": "frontend" },
      { "path": "backend/app/routes/items.py", "role": "backend" }
    ],
    "related_terms": ["REST API", "fetch"],
    "suggested_followup_questions": ["..."],
    "answer_level": "beginner"
  }
}
```

**Pass criteria**

- Answer mentions frontend + backend/API/fetch
- At least one `related_files` entry
- No stack traces or secrets in response

**Verified by:** `TestStudentApiJourney.test_happy_path_endpoint_sequence`

---

## Backend integration test coverage

| Test class | What it covers |
|------------|----------------|
| `TestSampleProjectAnalysis` | Steps 3–8 (real analyzers on fixture) |
| `TestStudentApiJourney` | Steps 1–2, 12–15 (API contract with mocks) |
| `TestPipelineGenerationSteps` | All pipeline generation services invoked |
| `TestE2EFailureCases` | Negative paths (see below) |

### Running with live database

Integration tests use `@pytest.mark.integration` and require PostgreSQL:

```bash
docker compose up -d postgres redis
cd apps/api && alembic upgrade head
pytest app/tests/test_e2e_integration.py -m integration -v
# or:
make test-integration
```

Default `pytest` / `make test-api` **excludes** integration tests (`addopts = -m 'not integration'`).

**Files:** `apps/api/app/tests/test_e2e_integration.py`, `apps/api/app/tests/test_repositories.py`

---

## Frontend tests

### A. Mock API test (no browser)

**File:** `apps/web/e2e/student-flow.mock.test.ts`

```bash
cd apps/web
npm run test:e2e-mock
# or from repo root:
make test-e2e-mock
```

Vitest is configured in `apps/web/vitest.config.ts`.

### B. Playwright E2E (live UI against Docker Compose)

**Files:** `apps/web/e2e/student-flow.spec.ts`, `apps/web/playwright.config.ts`

**One-time setup**

```bash
cd apps/web
npm install
npx playwright install chromium
```

**Start stack with AI mock mode**

```bash
make stack-up-e2e
# uses .env.docker.e2e (AI_MOCK_MODE=true)
```

**Run tests**

```bash
make test-playwright
# or:
cd apps/web && npm run test:e2e
```

**Environment (optional overrides)**

```env
E2E_API_BASE_URL=http://localhost:8000
E2E_WEB_BASE_URL=http://localhost:3000
E2E_DEMO_USER_ID=11111111-1111-4111-8111-111111111111
```

**Test cases**

| ID | Test | Steps | Assert |
|----|------|-------|--------|
| E2E-01 | Create and upload | New project → upload `shop-demo.zip` | Redirect to processing |
| E2E-02 | Processing completes | Wait for status 100% | Link to Learn enabled |
| E2E-03 | Learn sections visible | Open `/learn` | Overview, Frontend, Backend, Database in sidebar |
| E2E-04 | Learning path | Scroll to timeline | Roadmap steps shown |
| E2E-05 | Ask AI | Ask page → type question → submit | Answer + file chips visible |
| E2E-06 | Viva prep | Open `/viva` | Flashcard with question text |
| E2E-07 | Industry upgrade | Open `/industry-upgrade` | Maturity score card |

**Playwright pseudocode**

```typescript
test("student learns full-stack project", async ({ page }) => {
  await page.goto("/projects/new");
  await page.fill('[name="title"]', "Shop Mentor Demo");
  await page.setInputFiles('input[type="file"]', "fixtures/shop-demo.zip");
  await page.click('button:has-text("Upload")');
  await expect(page.getByText("Processing complete")).toBeVisible({ timeout: 120_000 });
  await page.click('a:has-text("Learn")');
  await expect(page.getByRole("heading", { name: /overview/i })).toBeVisible();
  await page.click('a:has-text("Ask AI")');
  await page.fill("textarea", "Explain how frontend talks to backend");
  await page.click('button:has-text("Ask")');
  await expect(page.getByText(/fetch|api|backend/i)).toBeVisible();
});
```

---

## Failure cases

| Case | Trigger | Expected HTTP | Error code | Test |
|------|---------|---------------|------------|------|
| Invalid ZIP | Upload `.tar.gz` or `.txt` | 400 | `UPLOAD_VALIDATION_ERROR` | `test_invalid_zip_extension_rejected` |
| Corrupted ZIP | Bytes `not-a-valid-zip` | 400 / extract error | `ZIP_CORRUPTED` | `test_corrupted_zip_rejected_on_extraction` |
| Huge file | File > `MAX_UPLOAD_SIZE_MB` | 400 | `UPLOAD_VALIDATION_ERROR` | `test_huge_upload_rejected` |
| Missing backend | Frontend-only ZIP | 200 process OK | Backend = None/Unknown in stack | `test_frontend_only_project_has_no_backend_framework` |
| AI provider failure (Ask) | LLM timeout | 502 | `LLM_PROVIDER_ERROR` | `test_ai_provider_failure_returns_502_on_ask` |
| AI failure (pipeline) | LLM down during explanations | Job failed | `LLM_PROVIDER_ERROR` logged | `test_pipeline_marks_failed_when_explanations_fail` |
| ZipSlip attack | Path `../evil.txt` in ZIP | 400 | `ZIP_SLIP_DETECTED` | Existing `test_zip_extraction.py` |
| No upload before process | Process without upload | 400 | `PIPELINE_VALIDATION_ERROR` | Existing `test_processing_pipeline.py` |

### Student-visible behavior on failures

- **Upload errors:** Inline error on upload page; no processing started
- **Processing failure:** Processing page shows failed step + retry button
- **Ask AI failure:** Toast/error message; suggest retry later
- **Missing backend:** Learn page still loads; backend/database sections note "Not detected"

---

## Expected outputs checklist

After successful processing of the sample ZIP:

- [ ] Project `status` = `completed`
- [ ] ≥ 8 files in inventory
- [ ] Tech stack summary includes React, FastAPI, PostgreSQL
- [ ] ≥ 2 modules (frontend, backend)
- [ ] ≥ 8 explanation sections including `viva`
- [ ] ≥ 1 Mermaid diagram
- [ ] ≥ 5 glossary terms
- [ ] Learning roadmap with ≥ 5 steps
- [ ] Viva prep with ≥ 10 questions
- [ ] Ask AI returns answer referencing `App.tsx` or `items.py`

---

## CI integration

GitHub Actions workflow: `.github/workflows/e2e.yml`

| Job | What runs |
|-----|-----------|
| `backend-unit-e2e` | `pytest` (excludes `@pytest.mark.integration`) |
| `backend-integration` | Postgres service + `pytest -m integration` |
| `frontend-mock-e2e` | `npm run test:e2e-mock` (Vitest) |
| `playwright-e2e` | `docker compose --env-file .env.docker.e2e up` + Playwright |

---

## Related documentation

- [api-contracts.md](./api-contracts.md) — endpoint reference
- [deployment.md](./deployment.md) — Docker and production hosting
- [production-checklist.md](./production-checklist.md) — pre-launch verification
