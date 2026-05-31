# Projiverse Project Mentor — System Architecture

## Overview

Projiverse Project Mentor is a **Project Intelligence Engine** for college students. Students upload academic project code (ZIP or GitHub URL). The system statically analyzes the codebase and generates mentor-style explanations at beginner, viva, and industry depth levels.

## High-level diagram

```mermaid
flowchart TB
  subgraph client [Client]
    Web[Next.js Web App]
  end

  subgraph api [API Layer]
    FastAPI[FastAPI]
  end

  subgraph async [Async Processing]
    Worker[Celery/RQ Worker]
    Redis[(Redis)]
  end

  subgraph data [Data]
    PG[(PostgreSQL)]
    Storage[Object Storage]
    Vector[(pgvector / Qdrant)]
  end

  subgraph external [External]
    LLM[OpenRouter LLM]
    GitHub[GitHub API]
  end

  Web -->|REST| FastAPI
  FastAPI --> PG
  FastAPI --> Redis
  FastAPI --> Storage
  FastAPI --> Worker
  Worker --> Redis
  Worker --> PG
  Worker --> Storage
  Worker --> LLM
  Worker --> Vector
  Worker --> GitHub
```

## Monorepo layout

| Path | Responsibility |
|------|----------------|
| `apps/web` | UI, upload flow, explanation rendering, chat |
| `apps/api` | REST API, validation, job enqueue, persistence |
| `packages/shared` | Shared TS types and API contracts |
| `infra/` | Docker, DB init, dev scripts |

## Backend layers

Requests flow **top-down**; dependencies point inward:

```
api/routes → services → repositories → models/db
                ↓
         parsers / analyzers / ai / workers
```

- **Routes** — HTTP, auth, pagination, no business logic
- **Services** — orchestrate workflows (upload → analyze → generate)
- **Repositories** — SQL only
- **Workers** — long-running pipelines; update job status in Redis + DB
- **Parsers** — safe ingestion (ZIP slip protection, no code execution)
- **Analyzers** — deterministic static detection (stack, folders, configs)
- **AI** — LLM calls via OpenRouter; prompts in `app/ai/prompts/`

## Analysis pipeline (planned)

1. Accept upload or GitHub URL
2. Store artifact in object storage
3. Enqueue `AnalysisJob`
4. Worker: extract → build file tree → run analyzers
5. Worker: generate sections (overview, architecture, glossary, diagrams)
6. Persist `Explanation` records
7. Optional: chunk + embed code for RAG chat
8. Client polls status or receives SSE/WebSocket updates

## Frontend architecture

- **App Router** — file-based routes under `app/`
- **features/** — vertical slices (upload, analysis, explanation, chat)
- **components/** — shared UI; **components/ui/** — shadcn primitives
- **services/** — API calls via TanStack Query hooks in features
- **packages/shared** — single source of truth for API shapes (manual until codegen)

## Extensibility guidelines

- Add new API resources as `routes/` + `services/` + `repositories/` + `schemas/`
- Add new explanation sections as DB rows + prompt template + renderer component
- Keep LLM prompts versioned in git under `app/ai/prompts/`
- Never execute uploaded code — static analysis only
