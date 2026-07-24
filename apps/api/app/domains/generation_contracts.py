from dataclasses import dataclass, field
from typing import Any, Protocol

from pydantic import BaseModel

from app.domains.llm_models import LLMErrorCategory


@dataclass(frozen=True)
class GenerationRequest:
    model: str
    capability: str
    prompt_version: str
    system_prompt: str
    user_prompt: str
    output_schema: type[BaseModel]
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class GenerationResponse:
    output: BaseModel
    provider: str
    model: str
    response_id: str | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


class ProviderError(Exception):
    def __init__(self, category: LLMErrorCategory, code: str, message: str):
        super().__init__(message)
        self.category = category
        self.code = code
        self.message = message


class LLMProvider(Protocol):
    name: str

    async def generate(self, request: GenerationRequest) -> GenerationResponse: ...
