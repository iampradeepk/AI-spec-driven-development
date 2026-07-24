# Milestone 5: Feature Brief generation

Feature Brief generation is synchronous and provider-neutral. `LLMProvider` accepts a versioned
generation request and returns a typed response. The development stack defaults to the deterministic
fake provider; `LLM_PROVIDER=openai` enables the OpenAI Responses adapter.

The OpenAI adapter uses `responses.parse` with `FeatureBriefOutput` as its Pydantic structured-output
schema. The model remains environment-configurable and defaults to `gpt-5.6-terra`. This follows the
[OpenAI Structured Outputs guide](https://developers.openai.com/api/docs/guides/structured-outputs).

## Context and validation

- Only `READY` sources enter model context. Failed sources remain visible but are recorded as
  excluded in the LLM run.
- Source blocks are quoted and explicitly treated as untrusted data. Common embedded instruction
  patterns are flagged in run metadata.
- Provider source references must match included source IDs.
- Acceptance criteria are deduplicated and assigned deterministic content-derived `AC-*` IDs.
- Missing facts must be represented as assumptions or open questions by the versioned prompt.
- Review feedback is included when regenerating after changes are requested.

## Failure behavior

Timeouts, refusals, malformed output, business-validation failures, missing configuration, and other
provider failures are categorized on an `LLMRun`. They do not create an artifact or advance the
workflow. Replaying the same idempotency key returns the original success or failure without another
provider call.

Every successful version records its LLM run ID, provider, model, prompt version, token usage,
latency, source IDs, prompt hash, and sanitized provider metadata. Live-provider tests remain opt-in;
the default test suite uses deterministic and sanitized response fixtures.
