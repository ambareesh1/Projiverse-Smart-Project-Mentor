#!/bin/sh
set -e

if [ "${RUN_MIGRATIONS_ON_STARTUP:-true}" = "true" ]; then
  echo "Running database migrations..."
  alembic upgrade head
fi

if [ "${SEED_ON_STARTUP:-false}" = "true" ]; then
  echo "Seeding demo data..."
  python -m app.db.seed
fi

WORKERS="${WEB_CONCURRENCY:-2}"
HOST="${HOST:-0.0.0.0}"
PORT="${PORT:-8000}"

if [ "${UVICORN_RELOAD:-false}" = "true" ]; then
  exec uvicorn app.main:app --host "$HOST" --port "$PORT" --reload
fi

exec uvicorn app.main:app --host "$HOST" --port "$PORT" --workers "$WORKERS"
