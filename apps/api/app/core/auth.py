from typing import Annotated
from uuid import UUID

from fastapi import Depends

from app.core.config import Settings, get_settings


def get_current_user_id(settings: Annotated[Settings, Depends(get_settings)]) -> UUID:
    return settings.dev_user_id


CurrentUserId = Annotated[UUID, Depends(get_current_user_id)]
