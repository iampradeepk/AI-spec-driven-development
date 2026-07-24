from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import CurrentUserId
from app.core.config import Settings, get_settings
from app.db.session import get_session
from app.domains.artifact_schemas import ArtifactRead
from app.domains.generation_contracts import LLMProvider
from app.domains.generation_service import GenerationService
from app.domains.llm_providers import provider_for_settings
from app.domains.llm_schemas import LLMRunList, LLMRunRead

router = APIRouter(tags=["generation"])
Session = Annotated[AsyncSession, Depends(get_session)]
SettingsDep = Annotated[Settings, Depends(get_settings)]
IdempotencyKey = Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=255)]


def get_llm_provider(settings: SettingsDep) -> LLMProvider:
    return provider_for_settings(
        settings.llm_provider, settings.openai_api_key, settings.llm_timeout_seconds
    )


ProviderDep = Annotated[LLMProvider, Depends(get_llm_provider)]


@router.post("/workflows/{workflow_id}/generate-next", response_model=ArtifactRead)
async def generate_next(
    workflow_id: UUID,
    session: Session,
    settings: SettingsDep,
    provider: ProviderDep,
    user_id: CurrentUserId,
    idempotency_key: IdempotencyKey,
) -> ArtifactRead:
    return await GenerationService(session, settings, provider).generate_next(
        workflow_id, user_id, idempotency_key
    )


@router.get("/workflows/{workflow_id}/llm-runs", response_model=LLMRunList)
async def list_llm_runs(
    workflow_id: UUID, session: Session, settings: SettingsDep, provider: ProviderDep
) -> LLMRunList:
    return await GenerationService(session, settings, provider).list_runs(workflow_id)


@router.get("/llm-runs/{run_id}", response_model=LLMRunRead)
async def get_llm_run(
    run_id: UUID, session: Session, settings: SettingsDep, provider: ProviderDep
) -> LLMRunRead:
    return await GenerationService(session, settings, provider).get_run(run_id)
