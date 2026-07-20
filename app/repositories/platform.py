import uuid
from typing import List

from sqlalchemy.orm import Session

from app.repositories.base import TenantRepository
from app.models.platform import Notification, AuditLog, FileAsset


class NotificationRepository(TenantRepository[Notification]):
    def __init__(self, db: Session, tenant_id: uuid.UUID):
        super().__init__(Notification, db, tenant_id)

    def list_for_user(self, user_id: uuid.UUID, unread_only: bool = False) -> List[Notification]:
        q = self.db.query(Notification).filter(
            Notification.tenant_id == self.tenant_id, Notification.recipient_user_id == user_id
        )
        if unread_only:
            q = q.filter(Notification.is_read == False)  # noqa: E712
        return q.order_by(Notification.created_at.desc()).all()


class AuditLogRepository(TenantRepository[AuditLog]):
    def __init__(self, db: Session, tenant_id: uuid.UUID):
        super().__init__(AuditLog, db, tenant_id)

    def list_for_entity(self, entity_type: str, entity_id: uuid.UUID) -> List[AuditLog]:
        return (
            self.db.query(AuditLog)
            .filter(
                AuditLog.tenant_id == self.tenant_id,
                AuditLog.entity_type == entity_type,
                AuditLog.entity_id == entity_id,
            )
            .order_by(AuditLog.created_at.desc())
            .all()
        )

    def filtered_query(self, action: str = None, entity_type: str = None):
        q = self.query()
        if action:
            q = q.filter(AuditLog.action == action)
        if entity_type:
            q = q.filter(AuditLog.entity_type == entity_type)
        return q.order_by(AuditLog.created_at.desc())


class FileAssetRepository(TenantRepository[FileAsset]):
    def __init__(self, db: Session, tenant_id: uuid.UUID):
        super().__init__(FileAsset, db, tenant_id)

    def list_for_entity(self, entity_type: str, entity_id: uuid.UUID) -> List[FileAsset]:
        return (
            self.db.query(FileAsset)
            .filter(
                FileAsset.tenant_id == self.tenant_id,
                FileAsset.entity_type == entity_type,
                FileAsset.entity_id == entity_id,
            )
            .all()
        )
