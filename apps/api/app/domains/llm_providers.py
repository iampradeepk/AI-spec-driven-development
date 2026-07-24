from typing import Any

import openai
from openai import AsyncOpenAI
from pydantic import BaseModel, ValidationError

from app.domains.generation_contracts import (
    GenerationRequest,
    GenerationResponse,
    LLMProvider,
    ProviderError,
)
from app.domains.llm_models import LLMErrorCategory


class FakeLLMProvider:
    name = "fake"

    def __init__(self, *, output: BaseModel | None = None, error: ProviderError | None = None):
        self.output = output
        self.error = error
        self.calls: list[GenerationRequest] = []

    async def generate(self, request: GenerationRequest) -> GenerationResponse:
        self.calls.append(request)
        if self.error is not None:
            raise self.error
        output = self.output
        if output is None:
            output = request.output_schema.model_validate(request.metadata["fake_output"])
        return GenerationResponse(
            output=output,
            provider=self.name,
            model="deterministic-fixture",
            response_id="fake-response-1",
            input_tokens=100,
            output_tokens=200,
            metadata={"fixture": True},
        )


class OpenAIResponsesProvider:
    name = "openai"

    def __init__(self, api_key: str | None, timeout_seconds: float, client: Any | None = None):
        self.api_key = api_key
        self.timeout_seconds = timeout_seconds
        self.client = client

    async def generate(self, request: GenerationRequest) -> GenerationResponse:
        if not self.api_key:
            raise ProviderError(
                LLMErrorCategory.NOT_CONFIGURED,
                "OPENAI_API_KEY_MISSING",
                "OPENAI_API_KEY is required when LLM_PROVIDER=openai",
            )
        client = self.client or AsyncOpenAI(api_key=self.api_key, timeout=self.timeout_seconds)
        try:
            response = await client.responses.parse(
                model=request.model,
                input=[
                    {"role": "system", "content": request.system_prompt},
                    {"role": "user", "content": request.user_prompt},
                ],
                text_format=request.output_schema,
            )
        except openai.APITimeoutError as exc:
            raise ProviderError(
                LLMErrorCategory.TIMEOUT, "OPENAI_TIMEOUT", "OpenAI request timed out"
            ) from exc
        except openai.RateLimitError as exc:
            raise ProviderError(
                LLMErrorCategory.PROVIDER,
                "OPENAI_RATE_LIMITED",
                "OpenAI rate limits or quota were exceeded. Check account billing and limits, "
                "then retry.",
            ) from exc
        except openai.AuthenticationError as exc:
            raise ProviderError(
                LLMErrorCategory.NOT_CONFIGURED,
                "OPENAI_AUTHENTICATION_FAILED",
                "OpenAI rejected the configured API key.",
            ) from exc
        except ValidationError as exc:
            raise ProviderError(
                LLMErrorCategory.MALFORMED_OUTPUT, "OPENAI_INVALID_OUTPUT", str(exc)
            ) from exc
        except openai.APIError as exc:
            raise ProviderError(LLMErrorCategory.PROVIDER, "OPENAI_API_ERROR", str(exc)) from exc
        parsed = response.output_parsed
        if parsed is None:
            refusal = _find_refusal(response.model_dump(mode="json"))
            if refusal:
                raise ProviderError(LLMErrorCategory.REFUSAL, "OPENAI_REFUSAL", refusal)
            raise ProviderError(
                LLMErrorCategory.MALFORMED_OUTPUT,
                "OPENAI_MISSING_OUTPUT",
                "OpenAI returned no parsed structured output",
            )
        usage = response.usage
        return GenerationResponse(
            output=parsed,
            provider=self.name,
            model=request.model,
            response_id=response.id,
            input_tokens=usage.input_tokens if usage else None,
            output_tokens=usage.output_tokens if usage else None,
            metadata={"status": response.status},
        )


def _find_refusal(payload: dict[str, Any]) -> str | None:
    for item in payload.get("output", []):
        for content in item.get("content", []):
            if content.get("type") == "refusal":
                return str(content.get("refusal") or "The model refused the request")
    return None


def provider_for_settings(provider_name: str, api_key: str | None, timeout: float) -> LLMProvider:
    if provider_name == "openai":
        return OpenAIResponsesProvider(api_key, timeout)
    return FakeLLMProvider()
