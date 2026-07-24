import hashlib
import json
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import ConflictError
from app.domains.workflow_models import IdempotencyRecord
from app.domains.workflow_repository import WorkflowRepository


def request_hash(payload: dict[str, Any]) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode()
    return f"sha256:{hashlib.sha256(encoded).hexdigest()}"


class Idempotency:
    def __init__(
        self, session: AsyncSession, user_id: UUID, scope: str, key: str, payload: dict[str, Any]
    ):
        self.session = session
        self.user_id = user_id
        self.scope = scope
        self.key = key
        self.digest = request_hash(payload)

    async def replay(self) -> dict[str, Any] | None:
        record = await WorkflowRepository(self.session).idempotency(
            self.user_id, self.scope, self.key
        )
        if record is None:
            return None
        if record.request_hash != self.digest:
            raise ConflictError(
                "DUPLICATE_COMMAND", "The idempotency key was already used with a different request"
            )
        return record.response_json

    def remember(self, response: dict[str, Any]) -> None:
        self.session.add(
            IdempotencyRecord(
                user_id=self.user_id,
                command_scope=self.scope,
                idempotency_key=self.key,
                request_hash=self.digest,
                response_json=response,
            )
        )
