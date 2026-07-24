# Immutable Artifact Versions

**Status:** Accepted

## Context
Generated documents must remain reviewable and approvals must bind to exact content.

## Decision
Give artifacts stable identities and append immutable versions with structured data, Markdown, and a canonical SHA-256 hash.

## Alternatives
Mutable documents and chat transcripts as the authoritative record were rejected.

## Consequences
All edits create revisions; history and reproducibility improve.
