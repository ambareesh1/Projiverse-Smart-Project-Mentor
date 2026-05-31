#!/usr/bin/env bash
# Bootstrap local development environment (macOS / Linux / Git Bash)

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

echo "==> Copying environment files..."
cp -n apps/web/.env.example apps/web/.env.local 2>/dev/null || true
cp -n apps/api/.env.example apps/api/.env 2>/dev/null || true

echo "==> Installing Node dependencies..."
npm install

echo "==> Setting up Python virtual environment..."
cd apps/api
if [ ! -d .venv ]; then
  python3 -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate
pip install -e ".[dev]"
cd "$ROOT"

echo "==> Starting Docker infrastructure..."
docker compose up -d

echo ""
echo "Done. Run:"
echo "  make dev-api   # Terminal 1"
echo "  make dev-web   # Terminal 2"
