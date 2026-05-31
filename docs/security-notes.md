# Security Notes

Projiverse processes **untrusted student uploads**. Treat all uploaded code as hostile input.

## Core principles

1. **Never execute uploaded code** — no `npm install`, `python main.py`, Docker builds, or shell commands on user artifacts.
2. **Static analysis only** — read files as text/binary metadata; cap file counts and sizes.
3. **Assume secrets in uploads** — scan for common patterns; never log file contents that may contain credentials.
4. **Fail closed** — reject suspicious archives rather than partially processing them.

## Upload handling

| Control | Status |
|---------|--------|
| Max file size | Enforced via `MAX_UPLOAD_SIZE_MB` at API and reverse proxy |
| ZIP only | Extension, content-type, and magic-byte validation (`PK\\x03\\x04`) |
| Max extracted files | `MAX_EXTRACTED_FILE_COUNT` |
| Max per-file size | `MAX_EXTRACTED_FILE_BYTES` |
| Max total extracted size | `MAX_EXTRACTED_TOTAL_BYTES` |
| Zip bombs | Per-member compression ratio cap (`MAX_ZIP_COMPRESSION_RATIO`) |
| ZIP slip | Rejected via `ZipSlipError` — paths with `..` or absolute paths |
| Symlinks | Skipped during extraction |
| Dangerous files | `.exe`, `.dll`, `.so`, `.bat`, `.cmd`, `.ps1`, etc. never extracted |
| Hidden/system dirs | `__MACOSX`, `.svn`, `$Recycle.Bin`, `System Volume Information`, etc. ignored |
| Secret scanning | Post-extraction scan; results stored on `project_uploads` |
| Secret redaction | In-place redaction before chunking, Q&A, and LLM calls |
| Binary files | Size-limited; not sent raw to LLM |
| Deny lists | Ignore `node_modules/`, `.git/`, `venv/`, `__pycache__/`, build outputs |
| GitHub URLs | Allowlisted hosts; shallow clone; timeout; size limits |

## API security

- **Rate limiting** — `RateLimitMiddleware` (enable with `RATE_LIMIT_ENABLED=true`)
- **Input validation** — Pydantic schemas on all request bodies and query params
- **Structured logging** — JSON logs in production with `request_id`, `project_id`, and `job_id` where available; no PII or secrets in log fields
- **Global exception handling** — user-safe error envelopes via `AppError` subclasses; internal details and stack traces logged server-side only
- **Error detail sanitization** — sensitive keys (`api_key`, `password`, `token`, `traceback`, etc.) stripped from `error.details`
- **Docs disabled in production** — `/docs` and `/redoc` hidden when `DEBUG=false`
- **CORS** — restricted to known frontend origins via `CORS_ORIGINS`
- **Request tracing** — `X-Request-ID` header echoed on every response
- **Admin routes** — protect with `ADMIN_API_KEY` / `X-Admin-Key` in production

## Secrets management

- Store `OPENROUTER_API_KEY`, `ELEVENLABS_API_KEY`, DB credentials, and storage keys in environment variables
- Never commit `.env` files
- Use separate credentials per environment
- Startup validation (`validate_settings`) fails fast in production when required secrets are missing

## LLM / AI

- Sanitize and truncate code sent to external LLMs
- Do not send `.env`, key files, or detected secrets
- Version and audit prompt templates in `app/ai/prompts/`
- LLM failures surface as `LLMProviderError` with a generic user message; provider response bodies are not returned to clients

## Processing jobs

- Failed jobs record a user-safe `error_message` and stable `failure_code` — never raw stack traces
- Internal failure context (exception type, internal message) logged via `pipeline_failed` events
- Retries capped by `PROCESSING_MAX_RETRIES`; exhausted retries return `MAX_RETRIES_EXCEEDED`

## Health endpoints

- `/health`, `/health/db`, `/health/redis`, `/health/ai` (also under `/api/v1/health/*`)
- Dependency failures return HTTP 503 with a generic message — no connection strings or stack traces

## Data retention

- Define retention policy for uploads and generated explanations
- Support user-initiated deletion (GDPR-friendly design)

## Dependency hygiene

- Pin dependencies in `package.json` and `pyproject.toml`
- Run regular dependency audits in CI (to be added)

## Reporting

Document a security contact and responsible disclosure process before public launch.
