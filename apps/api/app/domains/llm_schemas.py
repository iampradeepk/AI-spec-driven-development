from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.domains.llm_models import LLMErrorCategory, LLMRunStatus


class LLMRunRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    workflow_step_id: UUID
    provider: str
    model: str
    capability: str
    prompt_version: str
    input_tokens: int | None
    output_tokens: int | None
    estimated_cost: Decimal | None
    latency_ms: int | None
    status: LLMRunStatus
    error_category: LLMErrorCategory | None
    error_code: str | None
    error_message: str | None
    request_json: dict[str, object]
    response_json: dict[str, object] | None
    started_at: datetime
    completed_at: datetime | None


class LLMRunList(BaseModel):
    items: list[LLMRunRead]
    total: int
