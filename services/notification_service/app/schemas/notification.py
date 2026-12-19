"""Pydantic contracts for notifications and support tickets."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


NotificationChannel = Literal["EMAIL", "SMS", "PUSH", "IN_APP"]


class Attachment(BaseModel):
    name: str
    url: str
    content_type: str | None = None


class NotifyRequest(BaseModel):
    user_id: str
    type: str = Field(min_length=2, max_length=60)
    title: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=10_000)
    channel: NotificationChannel = "IN_APP"
    attachments: list[Attachment] = Field(default_factory=list)


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    user_id: str
    type: str
    title: str
    body: str
    channel: NotificationChannel
    read: bool = False
    read_at: datetime | None = None
    created_at: datetime
    attachments: list[Attachment] = Field(default_factory=list)


class NotificationPreferences(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    user_id: str
    email_enabled: bool = True
    sms_enabled: bool = True
    push_enabled: bool = True
    in_app_enabled: bool = True
    quiet_hours_start: str | None = None
    quiet_hours_end: str | None = None


class NotificationPreferencesUpdate(BaseModel):
    email_enabled: bool = True
    sms_enabled: bool = True
    push_enabled: bool = True
    in_app_enabled: bool = True
    quiet_hours_start: str | None = None
    quiet_hours_end: str | None = None


class SupportTicketCreate(BaseModel):
    subject: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=1, max_length=10_000)
    priority: Literal["LOW", "NORMAL", "HIGH", "URGENT"] = "NORMAL"


class SupportTicketResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    user_id: str
    subject: str
    description: str
    priority: str
    status: str
    created_at: datetime
    updated_at: datetime
    messages: list[dict] = Field(default_factory=list)


# Compatibility names from the first notification skeleton.
Notification = NotificationResponse
