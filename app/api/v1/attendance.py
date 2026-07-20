import uuid
from datetime import date
from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.api.deps import get_current_tenant_id, require_permission
from app.repositories.attendance import AttendanceRepository
from app.services.attendance import AttendanceService
from app.schemas.attendance import CheckInRequest, CheckOutRequest, AttendanceOut

router = APIRouter(prefix="/attendance", tags=["Attendance"])


def _service(db: Session, tenant_id: uuid.UUID) -> AttendanceService:
    return AttendanceService(AttendanceRepository(db, tenant_id))


@router.post("/check-in", response_model=AttendanceOut, status_code=201,
             dependencies=[Depends(require_permission("attendance:mark"))])
def check_in(payload: CheckInRequest, db: Session = Depends(get_db),
             tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    return _service(db, tenant_id).check_in(tenant_id, payload.employee_id, payload.timestamp)


@router.post("/check-out", response_model=AttendanceOut,
             dependencies=[Depends(require_permission("attendance:mark"))])
def check_out(payload: CheckOutRequest, db: Session = Depends(get_db),
              tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    return _service(db, tenant_id).check_out(payload.employee_id, payload.timestamp)


@router.get("/employees/{employee_id}", response_model=List[AttendanceOut])
def list_attendance(employee_id: uuid.UUID, start: date, end: date, db: Session = Depends(get_db),
                     tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    return AttendanceRepository(db, tenant_id).list_for_employee_range(employee_id, start, end)
