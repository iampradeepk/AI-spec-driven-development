# Codex Project Instructions

## Objective
Build a governed, UI-based spec-driven development platform.

## Architectural rules
1. Use Next.js and TypeScript for the web application.
2. Use FastAPI, Pydantic, SQLAlchemy, and Alembic for the backend.
3. Use PostgreSQL as the source of truth.
4. Treat every generated output as a versioned artifact.
5. Never mutate an approved artifact version.
6. Never advance a workflow without an explicit approval record whose content hash matches the artifact version.
7. LLMs generate content but do not control workflow state.
8. Keep chat operations separate from workflow operations.
9. Use structured Pydantic outputs for generated artifacts.
10. Keep provider-specific code behind an abstraction.
11. Add tests for every workflow transition and approval rule.
12. Prefer domain-oriented modules and small, reviewable changes.
13. Update ADRs when architectural decisions change.

## Verification
- `pnpm lint`
- `pnpm test`
- `pnpm typecheck`
- `pnpm --filter @spec-driven/web build`
- `cd apps/api && pytest && ruff check . && mypy app`

## MVP constraints
- Development authentication only.
- Manual JIRA and Confluence input; no live integrations.
- PostgreSQL state machine; no Temporal.
- One OpenAI provider behind an abstraction.
- Synchronous generation; no coding-agent execution.
