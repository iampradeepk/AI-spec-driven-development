# Milestone 4: Governed workflow

The MVP workflow template is stored as ordered data and contains `FEATURE_BRIEF`,
`SPECIFICATION`, `PLAN`, and `TASKS`. The first step starts as available; successors remain
locked until the exact current artifact version is approved.

## State rules

- Only the active draft for the current stage can be submitted.
- Submission creates one approval request and changes the version and step to review pending.
- Approval recalculates the canonical content hash inside the transaction. A mismatch fails with
  `HASH_MISMATCH` and does not advance the workflow.
- Approval completes the current step and unlocks exactly one successor. Final task approval marks
  the workflow complete.
- Changes requested preserves the reviewed version and comment. A revision creates a new draft.
- Rejection pauses the workflow. Only an explicit restart makes that stage available again.
- Revisions of earlier approved stages reopen that stage and relock successors.

## Integrity and authorization

- Workflow runs, artifact versions, approval requests, and workflow steps use row-level locks during
  review transitions.
- Approval decisions and audit events are protected from update or delete by database triggers.
- Database uniqueness constraints enforce step ordering, one request/decision per version, and
  command idempotency.
- Commands require `Idempotency-Key`; an exact replay returns the original record, while reuse with a
  different request fails with `DUPLICATE_COMMAND`.
- `ApprovalPolicy` isolates the single development reviewer so RBAC can replace it later.

## API surface

- Start/read workflows and list their steps.
- Submit, approve, request changes, reject, and restart a rejected stage.
- Read the approval inbox, review comments, and feature audit history.

The automated suite covers every transition, stale hashes, retries, rejection/restart, immutable
history, authorization, and idempotent progression. Real LLM generation remains Milestone 5.
