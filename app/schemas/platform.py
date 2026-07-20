import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel

from app.models.platform import NotificationType, NotificationChannel


class NotificationCreate(BaseModel):
    recipient_user_id: uuid.UUID
    title: str
    message: str
    type: NotificationType = NotificationType.INFO
    channel: NotificationChannel = NotificationChannel.IN_APP


class NotificationOut(BaseModel):
    id: uuid.UUID
    recipient_user_id: uuid.UUID
    channel: NotificationChannel
    type: NotificationType
    title: str
    message: str
    is_read: bool
    created_at: datetime

    class Config:
        from_attributes = True


class AuditLogOut(BaseModel):
    id: uuid.UUID
    actor_user_id: Optional[uuid.UUID]
    action: str
    entity_type: str
    entity_id: uuid.UUID
    details: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class FileAssetOut(BaseModel):
    id: uuid.UUID
    filename: str
    content_type: str
    size_bytes: int
    entity_type: Optional[str]
    entity_id: Optional[uuid.UUID]
    created_at: datetime

    class Config:
        from_attributes = True


class SearchResultItem(BaseModel):
    entity_type: str
    entity_id: uuid.UUID
    label: str
    subtitle: Optional[str] = None


class SearchResponse(BaseModel):
    query: str
    results: list[SearchResultItem]
