import uuid
from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.api.deps import get_current_tenant_id, get_current_user
from app.models.identity import User
from app.repositories.platform import NotificationRepository
from app.services.notification import NotificationService
from app.schemas.platform import NotificationOut

router = APIRouter(prefix="/notifications", tags=["Notifications"])


def _service(db: Session, tenant_id: uuid.UUID) -> NotificationService:
    return NotificationService(NotificationRepository(db, tenant_id))


@router.get("/me", response_model=List[NotificationOut])
def list_my_notifications(unread_only: bool = False, db: Session = Depends(get_db),
                           tenant_id: uuid.UUID = Depends(get_current_tenant_id),
                           current_user: User = Depends(get_current_user)):
    return NotificationRepository(db, tenant_id).list_for_user(current_user.id, unread_only=unread_only)


@router.post("/{notification_id}/read", response_model=NotificationOut)
def mark_notification_read(notification_id: uuid.UUID, db: Session = Depends(get_db),
                            tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    return _service(db, tenant_id).mark_read(notification_id)


@router.post("/read-all")
def mark_all_read(db: Session = Depends(get_db), tenant_id: uuid.UUID = Depends(get_current_tenant_id),
                   current_user: User = Depends(get_current_user)):
    count = _service(db, tenant_id).mark_all_read(current_user.id)
    return {"marked_read": count}
