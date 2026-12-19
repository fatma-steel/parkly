"""Notification-domain business rules."""

from services.notification_service.app.db.repositories.notifications import NotificationRepositoryProtocol
from services.notification_service.app.schemas.notification import (
    NotificationPreferences,
    NotificationPreferencesUpdate,
    NotificationResponse,
    NotifyRequest,
    SupportTicketCreate,
    SupportTicketResponse,
)


class NotificationService:
    def __init__(self, repository: NotificationRepositoryProtocol) -> None:
        self.repo = repository

    async def send(self, data: NotifyRequest) -> NotificationResponse:
        return await self.repo.add(data)

    async def for_user(self, user_id: str, unread_only: bool = False) -> list[NotificationResponse]:
        return await self.repo.by_user(user_id, unread_only)

    async def mark_read(self, notification_id: str, user_id: str) -> NotificationResponse:
        return await self.repo.mark_read(notification_id, user_id)

    async def get_preferences(self, user_id: str) -> NotificationPreferences:
        return await self.repo.get_preferences(user_id)

    async def set_preferences(
        self, user_id: str, data: NotificationPreferencesUpdate
    ) -> NotificationPreferences:
        return await self.repo.set_preferences(user_id, data)

    async def create_ticket(self, user_id: str, data: SupportTicketCreate) -> SupportTicketResponse:
        return await self.repo.create_ticket(user_id, data)

    async def tickets_me(self, user_id: str) -> list[SupportTicketResponse]:
        return await self.repo.tickets_by_user(user_id)
