.PHONY: setup dev db-up db-down db-test-up migrate test lint typecheck

setup:
	corepack enable
	pnpm install
	cd apps/api && python -m pip install -e ".[dev]"

db-up:
	docker compose --env-file .env -f infrastructure/docker-compose.yml up -d postgres

db-down:
	docker compose --env-file .env -f infrastructure/docker-compose.yml down

db-test-up: db-up
	docker compose --env-file .env -f infrastructure/docker-compose.yml exec -T postgres sh -c 'psql -U postgres -tc "SELECT 1 FROM pg_database WHERE datname = '\''specdriven_test'\''" | grep -q 1 || createdb -U postgres specdriven_test'
	cd apps/api && DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/specdriven_test alembic upgrade head

migrate:
	cd apps/api && alembic upgrade head

dev: db-up
	pnpm dev

test: db-test-up
	pnpm test
	cd apps/api && DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/specdriven_test pytest

lint:
	pnpm lint
	cd apps/api && ruff check .

typecheck:
	pnpm typecheck
	cd apps/api && mypy app
