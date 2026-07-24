# Human Approval Gates

**Status:** Accepted

## Context
Model output cannot safely determine governed lifecycle progression.

## Decision
Only an authorized explicit API command may approve the exact review-pending version and unlock its successor.

## Alternatives
Chat-based approval and autonomous model progression were rejected.

## Consequences
Transitions require transactional guards, hash validation, and durable decisions.
