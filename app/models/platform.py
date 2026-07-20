"""
Platform services module — cross-cutting infrastructure used by every
business module, not a business domain itself.

Notification: in-app notification queue for a user. EmailService/SMSService
(services/notification.py) are thin abstractions that, in this phase, log
to NotificationLog rather than calling a real provider — swapping in
SES/Twilio later only touches that one file.

AuditLog: append-only record of who did what to which entity. Written
explicitly by routes after a state-changing action succeeds (not via
middleware/signals), so what gets audited is an intentional decision per
endpoint, not a blanket dump of every request.

FileAsset: metadata for an uploaded file. The bytes live on disk (local
filesystem in this phase; storage_path is provider-agnostic so swapping
in S3/GCS later only touches services/storage.py) under
STORAGE_ROOT/{tenant_id}/{file_id}_{filename}. entity_type/entity_id let
a file attach to any record (invoice, employee, product...) without a
dedicated FK per module — a lightweight polymorphic association.
"""
import enum

from sqlalchemy import Column, String, ForeignKey, Boolean, Enum, Integer, Text
from sqlalchemy.dialects.postgresql import UUID

from app.core.database import TenantBaseModel


class NotificationType(str, enum.Enum):
    INFO = "info"
    SUCCESS = "success"
    WARNING = "warning"
    ERROR = "error"


class NotificationChannel(str, enum.Enum):
    IN_APP = "in_app"
    EMAIL = "email"
    SMS = "sms"


class Notification(TenantBaseModel):
    __tablename__ = "notifications"

    recipient_user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    channel = Column(Enum(NotificationChannel), default=NotificationChannel.IN_APP, nullable=False)
    type = Column(Enum(NotificationType), default=NotificationType.INFO, nullable=False)
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    is_read = Column(Boolean, default=False, nullable=False)


class AuditLog(TenantBaseModel):
    __tablename__ = "audit_logs"

    actor_user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)  # null = system action
    action = Column(String(100), nullable=False, index=True)  # "journal_entry.post", "leave_request.approve"
    entity_type = Column(String(100), nullable=False, index=True)  # "JournalEntry", "LeaveRequest"
    entity_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    details = Column(Text, nullable=True)  # free-text summary, e.g. "posted JE-0002, debit=1000 credit=1000"


class FileAsset(TenantBaseModel):
    __tablename__ = "file_assets"

    uploaded_by_user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    filename = Column(String(255), nullable=False)
    content_type = Column(String(100), nullable=False)
    size_bytes = Column(Integer, nullable=False)
    storage_path = Column(String(500), nullable=False)  # relative path on the storage backend
    entity_type = Column(String(100), nullable=True, index=True)  # e.g. "Invoice" -- optional attachment link
    entity_id = Column(UUID(as_uuid=True), nullable=True, index=True)
