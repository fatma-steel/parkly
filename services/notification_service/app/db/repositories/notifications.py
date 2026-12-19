"""Motor repositories for notification-domain collections."""

from datetime import datetime, timezone
from typing import Protocol
from uuid import uuid4

from pymongo import ASCENDING, DESCENDING, IndexModel

from py_common.errors import NotFoundError
from py_common.mongo import BaseMongoRepository, database
from services.notification_service.app.schemas.notification import (
    NotificationPreferences,
    NotificationPreferencesUpdate,
    NotificationResponse,
    NotifyRequest,
    SupportTicketCreate,
    SupportTicketResponse,
)


COLLECTION_NAMES = (
    "notifications",
    "notification_preferences",
    "audit_logs",
    "event_logs",
    "support_tickets",
    "system_settings",
    "user_preferences",
    "chat_messages",
    "import_jobs",
    "report_exports",
    "search_logs",
)


class NotificationRepositoryProtocol(Protocol):
    async def ensure_indexes(self) -> list[str]: ...
    async def add(self, data: NotifyRequest) -> NotificationResponse: ...
    async def by_user(self, user_id: str, unread_only: bool = False) -> list[NotificationResponse]: ...
    async def mark_read(self, notification_id: str, user_id: str) -> NotificationResponse: ...
    async def get_preferences(self, user_id: str) -> NotificationPreferences: ...
    async def set_preferences(self, user_id: str, data: NotificationPreferencesUpdate) -> NotificationPreferences: ...
    async def create_ticket(self, user_id: str, data: SupportTicketCreate) -> SupportTicketResponse: ...
    async def tickets_by_user(self, user_id: str) -> list[SupportTicketResponse]: ...


class NotificationRepository:
    """MongoDB repository with user-scoped filters on every user resource."""

    def __init__(self) -> None:
        self.notifications = BaseMongoRepository(database["notifications"])
        self.notification_preferences = BaseMongoRepository(database["notification_preferences"])
        self.support_tickets = BaseMongoRepository(database["support_tickets"])

    async def ensure_indexes(self) -> list[str]:
        created: list[str] = []
        created.extend(
            await self.notifications.ensure_indexes(
                [
                    IndexModel([("user_id", ASCENDING), ("created_at", DESCENDING)], name="ix_notifications_user_created"),
                    IndexModel([("type", ASCENDING)], name="ix_notifications_type"),
                    IndexModel([("user_id", ASCENDING), ("read", ASCENDING)], name="ix_notifications_user_read"),
                ]
            )
        )
        created.extend(
            await self.notification_preferences.ensure_indexes(
                [IndexModel([("user_id", ASCENDING)], unique=True, name="uq_notification_preferences_user")]
            )
        )
        created.extend(
            await self.support_tickets.ensure_indexes(
                [
                    IndexModel([("user_id", ASCENDING), ("created_at", DESCENDING)], name="ix_support_tickets_user_created"),
                    IndexModel([("status", ASCENDING)], name="ix_support_tickets_status"),
                ]
            )
        )
        # Ensure the other notification-domain collections exist and have useful audit indexes.
        for name in COLLECTION_NAMES:
            collection = database[name]
            if name in {"notifications", "notification_preferences", "support_tickets"}:
                continue
            indexes = [IndexModel([("created_at", DESCENDING)], name=f"ix_{name}_created")]
            if name in {"audit_logs", "event_logs", "search_logs"}:
                indexes.append(IndexModel([("user_id", ASCENDING), ("created_at", DESCENDING)], name=f"ix_{name}_user_created"))
            elif name == "system_settings":
                indexes.append(IndexModel([("key", ASCENDING)], unique=True, name="uq_system_settings_key"))
            elif name == "user_preferences":
                indexes.append(IndexModel([("user_id", ASCENDING)], unique=True, name="uq_user_preferences_user"))
            elif name == "chat_messages":
                indexes.append(IndexModel([("conversation_id", ASCENDING), ("created_at", DESCENDING)], name="ix_chat_messages_conversation_created"))
            elif name in {"import_jobs", "report_exports"}:
                indexes.append(IndexModel([("user_id", ASCENDING), ("created_at", DESCENDING)], name=f"ix_{name}_user_created"))
            created.extend(await collection.create_indexes(indexes))
        return created

    @staticmethod
    def _notification(document: dict) -> NotificationResponse:
        document.pop("_id", None)
        return NotificationResponse.model_validate(document)

    @staticmethod
    def _preferences(document: dict) -> NotificationPreferences:
        document.pop("_id", None)
        return NotificationPreferences.model_validate(document)

    @staticmethod
    def _ticket(document: dict) -> SupportTicketResponse:
        document.pop("_id", None)
        return SupportTicketResponse.model_validate(document)

    async def add(self, data: NotifyRequest) -> NotificationResponse:
        item = NotificationResponse(
            id=str(uuid4()),
            created_at=datetime.now(timezone.utc),
            read=False,
            read_at=None,
            **data.model_dump(),
        )
        await self.notifications.insert_one(item.model_dump(mode="python"))
        return item

    async def by_user(self, user_id: str, unread_only: bool = False) -> list[NotificationResponse]:
        filter_: dict[str, object] = {"user_id": user_id}
        if unread_only:
            filter_["read"] = False
        documents = await self.notifications.find(filter_, limit=100, sort=[("created_at", -1)])
        return [self._notification(document) for document in documents]

    async def mark_read(self, notification_id: str, user_id: str) -> NotificationResponse:
        await self.notifications.update_one(
            {"id": notification_id, "user_id": user_id},
            {"$set": {"read": True, "read_at": datetime.now(timezone.utc)}},
        )
        document = await self.notifications.find_one({"id": notification_id, "user_id": user_id})
        if not document:
            raise NotFoundError("NOTIFICATION_NOT_FOUND", "Bildirim bulunamadı")
        return self._notification(document)

    async def get_preferences(self, user_id: str) -> NotificationPreferences:
        document = await self.notification_preferences.find_one({"user_id": user_id})
        if document:
            return self._preferences(document)
        return NotificationPreferences(user_id=user_id)

    async def set_preferences(self, user_id: str, data: NotificationPreferencesUpdate) -> NotificationPreferences:
        item = NotificationPreferences(user_id=user_id, **data.model_dump())
        await self.notification_preferences.update_one(
            {"user_id": user_id},
            {"$set": item.model_dump(mode="python")},
            upsert=True,
        )
        return item

    async def create_ticket(self, user_id: str, data: SupportTicketCreate) -> SupportTicketResponse:
        now = datetime.now(timezone.utc)
        item = SupportTicketResponse(
            id=str(uuid4()),
            user_id=user_id,
            status="OPEN",
            created_at=now,
            updated_at=now,
            messages=[],
            **data.model_dump(),
        )
        await self.support_tickets.insert_one(item.model_dump(mode="python"))
        return item

    async def tickets_by_user(self, user_id: str) -> list[SupportTicketResponse]:
        documents = await self.support_tickets.find(
            {"user_id": user_id}, limit=100, sort=[("created_at", -1)]
        )
        return [self._ticket(document) for document in documents]


class InMemoryNotificationRepository:
    """In-memory adapter used by tests without a running MongoDB instance."""

    def __init__(self) -> None:
        self.notifications: dict[str, NotificationResponse] = {}
        self.preferences: dict[str, NotificationPreferences] = {}
        self.tickets: dict[str, SupportTicketResponse] = {}

    async def ensure_indexes(self) -> list[str]:
        return []

    async def add(self, data: NotifyRequest) -> NotificationResponse:
        item = NotificationResponse(
            id=str(uuid4()),
            created_at=datetime.now(timezone.utc),
            read=False,
            read_at=None,
            **data.model_dump(),
        )
        self.notifications[item.id] = item
        return item

    async def by_user(self, user_id: str, unread_only: bool = False) -> list[NotificationResponse]:
        return [
            item
            for item in self.notifications.values()
            if item.user_id == user_id and (not unread_only or not item.read)
        ]

    async def mark_read(self, notification_id: str, user_id: str) -> NotificationResponse:
        item = self.notifications.get(notification_id)
        if not item or item.user_id != user_id:
            raise NotFoundError("NOTIFICATION_NOT_FOUND", "Bildirim bulunamadı")
        updated = item.model_copy(update={"read": True, "read_at": datetime.now(timezone.utc)})
        self.notifications[notification_id] = updated
        return updated

    async def get_preferences(self, user_id: str) -> NotificationPreferences:
        return self.preferences.get(user_id, NotificationPreferences(user_id=user_id))

    async def set_preferences(self, user_id: str, data: NotificationPreferencesUpdate) -> NotificationPreferences:
        item = NotificationPreferences(user_id=user_id, **data.model_dump())
        self.preferences[user_id] = item
        return item

    async def create_ticket(self, user_id: str, data: SupportTicketCreate) -> SupportTicketResponse:
        now = datetime.now(timezone.utc)
        item = SupportTicketResponse(
            id=str(uuid4()), user_id=user_id, status="OPEN", created_at=now, updated_at=now,
            messages=[], **data.model_dump()
        )
        self.tickets[item.id] = item
        return item

    async def tickets_by_user(self, user_id: str) -> list[SupportTicketResponse]:
        return [item for item in self.tickets.values() if item.user_id == user_id]
