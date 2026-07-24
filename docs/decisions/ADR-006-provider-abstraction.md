# Provider Abstraction

**Status:** Accepted

## Context
The MVP uses OpenAI, but domain logic must not depend on a vendor.

## Decision
Route capability-specific generation requests through an application-owned provider protocol.

## Alternatives
Calling a provider SDK directly from routes or workflow services was rejected.

## Consequences
Adapters normalize responses and metadata; a deterministic fake supports tests.
