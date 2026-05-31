# Projiverse Project Mentor AI — common development commands
# Windows: use Git Bash, WSL, or run equivalent commands from README.

.PHONY: help install infra-up infra-down stack-up stack-down stack-up-e2e dev-web dev-api lint lint-web lint-api test-api test-e2e test-e2e-mock test-integration test-playwright clean db-migrate

help:
	@echo "Projiverse Project Mentor — available commands:"
	@echo "  make install      Install frontend and backend dependencies"
	@echo "  make infra-up     Start PostgreSQL and Redis only"
	@echo "  make stack-up     Start full stack (postgres, redis, api, web)"
	@echo "  make stack-up-e2e Start full stack with AI_MOCK_MODE for E2E"
	@echo "  make stack-down   Stop all Docker services"
	@echo "  make infra-down   Stop infrastructure containers"
	@echo "  make dev-web      Run Next.js dev server"
	@echo "  make dev-api      Run FastAPI dev server"
	@echo "  make lint         Lint frontend and backend"
	@echo "  make lint-web     Lint frontend only"
	@echo "  make lint-api     Lint backend only"
	@echo "  make test-api     Run backend tests (excludes integration)"
	@echo "  make test-e2e     Run mock backend E2E student flow tests"
	@echo "  make test-e2e-mock Run Vitest mock learn-flow expectations"
	@echo "  make test-integration Run PostgreSQL integration E2E tests"
	@echo "  make test-playwright Run Playwright UI E2E (requires stack-up-e2e)"
	@echo "  make db-migrate   Run Alembic migrations"
	@echo "  make clean        Remove build artifacts and caches"

install:
	cd apps/web && npm install
	cd apps/api && pip install -e ".[dev]"

infra-up:
	docker compose up -d postgres redis

stack-up:
	docker compose --env-file .env.docker up --build -d

stack-up-e2e:
	docker compose --env-file .env.docker.e2e up --build -d

stack-down:
	docker compose --env-file .env.docker down
	docker compose --env-file .env.docker.e2e down 2>/dev/null || true

infra-down:
	docker compose down

dev-web:
	cd apps/web && npm run dev

dev-api:
	cd apps/api && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

lint: lint-web lint-api

lint-web:
	cd apps/web && npm run lint

lint-api:
	cd apps/api && ruff check app && ruff format --check app

test-api:
	cd apps/api && pytest

test-e2e:
	cd apps/api && pytest app/tests/test_e2e_student_flow.py -v

test-e2e-mock:
	cd apps/web && npm run test:e2e-mock

test-integration:
	cd apps/api && pytest app/tests/test_e2e_integration.py app/tests/test_repositories.py -m integration -v

test-playwright:
	mkdir -p apps/web/e2e/fixtures
	cp apps/api/app/tests/fixtures/shop-demo.zip apps/web/e2e/fixtures/shop-demo.zip
	cd apps/web && npm run test:e2e

db-migrate:
	cd apps/api && alembic upgrade head

db-seed:
	cd apps/api && python -m app.db.seed

db-revision:
	cd apps/api && alembic revision --autogenerate -m "$(msg)"

clean:
	rm -rf apps/web/.next apps/web/node_modules/.cache
	find apps/api -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find apps/api -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null || true
