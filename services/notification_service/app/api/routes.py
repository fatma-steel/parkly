"""Notification and support-ticket API routes."""

from fastapi import APIRouter, Depends, Query

from py_common.auth import CurrentUser, get_current_user
from services.notification_service.app.db.repositories.notifications import NotificationRepository
from services.notification_service.app.dependencies import require_internal_token
from services.notification_service.app.schemas.notification import (
    NotificationPreferences,
    NotificationPreferencesUpdate,
    NotificationResponse,
    NotifyRequest,
    SupportTicketCreate,
    SupportTicketResponse,
)
from services.notification_service.app.services.notification import NotificationService

router = APIRouter(prefix="/notifications", tags=["notifications"])
repository = NotificationRepository()
service = NotificationService(repository)


@router.post(
    "/notify",
    response_model=NotificationResponse,
    dependencies=[Depends(require_internal_token)],
)
async def notify(data: NotifyRequest):
    return await service.send(data)


@router.get("/me", response_model=list[NotificationResponse])
async def mine(
    unread_only: bool = Query(False),
    user: CurrentUser = Depends(get_current_user),
):
    return await service.for_user(user.id, unread_only)


@router.patch("/{notification_id}/read", response_model=NotificationResponse)
async def mark_read(notification_id: str, user: CurrentUser = Depends(get_current_user)):
    return await service.mark_read(notification_id, user.id)


@router.get("/me/preferences", response_model=NotificationPreferences)
async def get_preferences(user: CurrentUser = Depends(get_current_user)):
    return await service.get_preferences(user.id)


@router.put("/me/preferences", response_model=NotificationPreferences)
async def set_preferences(
    data: NotificationPreferencesUpdate,
    user: CurrentUser = Depends(get_current_user),
):
    return await service.set_preferences(user.id, data)


@router.post("/support/tickets", response_model=SupportTicketResponse)
async def create_ticket(
    data: SupportTicketCreate,
    user: CurrentUser = Depends(get_current_user),
):
    return await service.create_ticket(user.id, data)


@router.get("/support/tickets/me", response_model=list[SupportTicketResponse])
async def tickets_me(user: CurrentUser = Depends(get_current_user)):
    return await service.tickets_me(user.id)
