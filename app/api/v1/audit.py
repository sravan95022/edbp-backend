import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.pagination import PageParams, Page, paginate
from app.api.deps import get_current_tenant_id, require_permission
from app.repositories.platform import AuditLogRepository
from app.schemas.platform import AuditLogOut

router = APIRouter(prefix="/audit-logs", tags=["Audit"])


@router.get(
    "", response_model=Page[AuditLogOut], dependencies=[Depends(require_permission("audit_log:view"))],
    summary="List audit logs", description="Paginated, filterable audit log listing.",
)
def list_audit_logs(
    action: Optional[str] = None,
    entity_type: Optional[str] = None,
    page: PageParams = Depends(),
    db: Session = Depends(get_db),
    tenant_id: uuid.UUID = Depends(get_current_tenant_id),
):
    query = AuditLogRepository(db, tenant_id).filtered_query(action=action, entity_type=entity_type)
    return paginate(query, page, AuditLogOut)


@router.get("/{entity_type}/{entity_id}", response_model=List[AuditLogOut],
            dependencies=[Depends(require_permission("audit_log:view"))])
def list_audit_logs_for_entity(entity_type: str, entity_id: uuid.UUID, db: Session = Depends(get_db),
                                tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    return AuditLogRepository(db, tenant_id).list_for_entity(entity_type, entity_id)
