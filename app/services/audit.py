import uuid
from typing import Optional

from app.repositories.platform import AuditLogRepository
from app.models.platform import AuditLog


class AuditService:
    def __init__(self, repository: AuditLogRepository):
        self.repository = repository

    def log(self, tenant_id: uuid.UUID, actor_user_id: Optional[uuid.UUID], action: str,
             entity_type: str, entity_id: uuid.UUID, details: str = None) -> AuditLog:
        entry = AuditLog(
            tenant_id=tenant_id, actor_user_id=actor_user_id, action=action,
            entity_type=entity_type, entity_id=entity_id, details=details,
        )
        return self.repository.create(entry)
