# Milestone 7: Hardening and acceptance

## Safety and recovery

- Integration tests refuse to run unless the database name is `specdriven_test`.
- Provider failures remain retryable with a new idempotency key and create no partial artifact.
- A generated draft cannot unlock or generate a downstream stage before approval.
- CI checks formatting, linting, strict typing, tests, the production web build, and the generated
  TypeScript client.

## Browser acceptance

The Playwright acceptance run creates a project, feature, and JIRA source; verifies locked stages;
observes provider failure recovery; requests a Feature Brief change; preserves version 1; generates
version 2; approves Brief, Specification, Plan, and Tasks; verifies exact input dependencies and the
traceability matrix; and reaches Ready for Development.

## Local profiles

Create deterministic demo context:

```text
python apps/api/scripts/seed_demo.py
```

Run the non-LLM benchmark from Docker:

```text
docker run --rm -v "<repository>:/workspace" -w /workspace/apps/api python:3.12-slim \
  python scripts/benchmark_local.py
```

Acceptance targets are API p95 below 500 ms and the project dashboard p95 below two seconds.
