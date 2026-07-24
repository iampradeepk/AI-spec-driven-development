# Structured LLM Output

**Status:** Accepted

## Context
Traceability and deterministic rendering cannot rely on arbitrary prose.

## Decision
Require schema-constrained provider output, validate it with Pydantic and business rules, then render Markdown.

## Alternatives
Markdown-first generation and post-hoc parsing were rejected.

## Consequences
Schema evolution is versioned and invalid responses never become artifacts.
