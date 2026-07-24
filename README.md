# Governed Spec-Driven Development Platform

Monorepo for a human-governed lifecycle from feature context to approved implementation tasks.

## Prerequisites

- Node.js 22+
- pnpm 9 (via Corepack)
- Python 3.12+
- Docker Desktop

## Local setup

1. Copy `.env.example` to `.env` and keep secrets out of source control.
2. Run `make setup` (or the equivalent commands on Windows).
3. Run `make db-up` and `make migrate`.
4. Start the API with `cd apps/api && uvicorn app.main:app --reload`.
5. Start the web app with `pnpm --filter @spec-driven/web dev`.

The web app runs at http://localhost:3000 and the API at http://localhost:8000.

## Run everything with Docker

```text
docker compose --env-file .env -f infrastructure/docker-compose.yml up -d --build --wait
```

Open http://localhost:3000. API documentation is available at http://localhost:8000/docs.
Stop the stack without deleting its database or uploads with:

```text
docker compose --env-file .env -f infrastructure/docker-compose.yml stop
```

## Milestones

Milestones 1–6 provide the platform foundation, project context and sources, immutable artifact
versions, the governed approval workflow, and structured LLM generation for Feature Brief,
Specification, Implementation Plan, and Tasks. Each downstream version records its exact approved
input version. The Tasks workspace exposes an acceptance-criterion traceability matrix, and approval
of Tasks marks the workflow Ready for Development.

Development Docker uses the deterministic fake provider unless `LLM_PROVIDER=openai` and
`OPENAI_API_KEY` are set. With the real provider enabled, every stage uses `OPENAI_MODEL`.

## Safe local verification

Backend integration tests are destructive by design and refuse to run against the development
database. `make test` creates, migrates, and uses `specdriven_test`.

Seed deterministic demo context with:

```text
python apps/api/scripts/seed_demo.py
```

Run the local non-LLM performance profile with:

```text
docker run --rm -v "<repository>:/workspace" -w /workspace/apps/api python:3.12-slim python scripts/benchmark_local.py
```
