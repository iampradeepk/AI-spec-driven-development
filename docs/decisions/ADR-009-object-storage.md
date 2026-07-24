# Storage Abstraction

**Status:** Accepted

## Context
Uploads need simple development storage and later production object storage.

## Decision
Put file persistence behind a protocol, using a local persisted volume first and S3 later.

## Alternatives
Database blobs and an S3-only development setup were rejected.

## Consequences
Database rows retain metadata and references while storage can change independently.
