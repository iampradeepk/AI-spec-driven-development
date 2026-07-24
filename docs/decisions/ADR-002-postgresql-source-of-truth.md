# PostgreSQL as Source of Truth

**Status:** Accepted

## Context
Workflow state and approvals require transactions, constraints, and durable relational history.

## Decision
Store authoritative application, workflow, approval, and audit data in PostgreSQL.

## Alternatives
Document databases and workflow-engine-only persistence were rejected.

## Consequences
Schema changes use Alembic; vector and object storage remain supplementary.
