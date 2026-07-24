from uuid import UUID

from app.core.config import Settings


class ApprovalPolicy:
    """MVP authorization seam; replace with RBAC without changing workflow rules."""

    def __init__(self, settings: Settings):
        self.settings = settings

    def can_review(self, user_id: UUID) -> bool:
        return user_id == self.settings.dev_user_id

    def can_approve(self, user_id: UUID) -> bool:
        return user_id == self.settings.dev_user_id
