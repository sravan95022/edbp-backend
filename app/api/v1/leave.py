import uuid
from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.api.deps import get_current_tenant_id, get_current_user, require_permission
from app.models.identity import User
from app.repositories.leave import LeaveTypeRepository, LeaveBalanceRepository, LeaveRequestRepository
from app.repositories.attendance import AttendanceRepository
from app.repositories.platform import AuditLogRepository
from app.services.leave import LeaveTypeService, LeaveRequestService
from app.services.attendance import AttendanceService
from app.services.audit import AuditService
from app.models.leave import LeaveType, LeaveRequest
from app.schemas.leave import (
    LeaveTypeCreate, LeaveTypeOut, LeaveBalanceOut, LeaveRequestCreate, LeaveRequestOut,
)

router = APIRouter(prefix="/leave", tags=["Leave"])


def _request_service(db: Session, tenant_id: uuid.UUID) -> LeaveRequestService:
    attendance_service = AttendanceService(AttendanceRepository(db, tenant_id))
    return LeaveRequestService(
        LeaveRequestRepository(db, tenant_id), LeaveBalanceRepository(db, tenant_id),
        LeaveTypeRepository(db, tenant_id), attendance_service,
    )


@router.post("/types", response_model=LeaveTypeOut, status_code=201,
             dependencies=[Depends(require_permission("leave_type:create"))])
def create_leave_type(payload: LeaveTypeCreate, db: Session = Depends(get_db),
                       tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    lt = LeaveType(tenant_id=tenant_id, **payload.model_dump())
    return LeaveTypeService(LeaveTypeRepository(db, tenant_id)).create(lt)


@router.get("/types", response_model=List[LeaveTypeOut])
def list_leave_types(db: Session = Depends(get_db), tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    return LeaveTypeService(LeaveTypeRepository(db, tenant_id)).list()


@router.get("/employees/{employee_id}/balances", response_model=List[LeaveBalanceOut])
def list_leave_balances(employee_id: uuid.UUID, year: int, db: Session = Depends(get_db),
                         tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    return LeaveBalanceRepository(db, tenant_id).list_for_employee(employee_id, year)


@router.post("/requests", response_model=LeaveRequestOut, status_code=201,
             dependencies=[Depends(require_permission("leave_request:create"))])
def create_leave_request(payload: LeaveRequestCreate, db: Session = Depends(get_db),
                          tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    req = LeaveRequest(tenant_id=tenant_id, **payload.model_dump())
    return _request_service(db, tenant_id).create(req)


@router.get("/employees/{employee_id}/requests", response_model=List[LeaveRequestOut])
def list_leave_requests(employee_id: uuid.UUID, db: Session = Depends(get_db),
                         tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    return LeaveRequestRepository(db, tenant_id).list_for_employee(employee_id)


@router.post("/requests/{request_id}/approve", response_model=LeaveRequestOut,
             dependencies=[Depends(require_permission("leave_request:approve"))])
def approve_leave_request(request_id: uuid.UUID, approver_employee_id: uuid.UUID,
                           db: Session = Depends(get_db), tenant_id: uuid.UUID = Depends(get_current_tenant_id),
                           current_user: User = Depends(get_current_user)):
    req = _request_service(db, tenant_id).approve(request_id, approver_employee_id)
    AuditService(AuditLogRepository(db, tenant_id)).log(
        tenant_id, current_user.id, "leave_request.approve", "LeaveRequest", req.id,
        details=f"Approved {req.days_count} day(s) leave",
    )
    return req


@router.post("/requests/{request_id}/reject", response_model=LeaveRequestOut,
             dependencies=[Depends(require_permission("leave_request:approve"))])
def reject_leave_request(request_id: uuid.UUID, db: Session = Depends(get_db),
                          tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    return _request_service(db, tenant_id).reject(request_id)
