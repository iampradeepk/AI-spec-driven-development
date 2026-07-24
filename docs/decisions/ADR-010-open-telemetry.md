# OpenTelemetry-Compatible Observability

**Status:** Accepted

## Context
Generation and workflow operations require correlated latency, usage, and failure data.

## Decision
Use structured correlation fields now and add OpenTelemetry instrumentation as workflows mature.

## Alternatives
Provider-specific telemetry and unstructured logs alone were rejected.

## Consequences
Request, workflow, artifact, and LLM identifiers form the telemetry contract.
