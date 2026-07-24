# PostgreSQL State Machine Before Temporal

**Status:** Accepted

## Context
The synchronous MVP does not yet need a distributed durable-workflow engine.

## Decision
Implement explicit templates, steps, states, and transition guards transactionally in PostgreSQL.

## Alternatives
Temporal from day one and an in-memory state machine were rejected.

## Consequences
The MVP stays operationally small; Temporal remains a later migration.
