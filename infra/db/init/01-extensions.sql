# PostgreSQL initialization scripts
# Files in this directory run once on first container start (docker-entrypoint-initdb.d).

-- Enable UUID generation (used by future tables)
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Optional: enable pgvector when RAG is implemented
-- CREATE EXTENSION IF NOT EXISTS vector;

-- Placeholder schema comment — Alembic migrations will own table DDL
-- See apps/api/app/db/migrations/
