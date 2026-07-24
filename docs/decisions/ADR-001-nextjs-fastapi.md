# Next.js and FastAPI

**Status:** Accepted

## Context
The product needs a rich TypeScript workspace UI and a Python-native structured LLM backend.

## Decision
Use Next.js App Router for the web application and FastAPI with Pydantic for the API.

## Alternatives
NestJS-only, Django, and a serverless frontend/backend were considered.

## Consequences
Frontend and backend deploy independently; generated OpenAPI keeps their contracts aligned.
