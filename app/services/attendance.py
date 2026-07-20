import uuid
from datetime import datetime, date as date_cls

from fastapi import HTTPException, status

from app.repositories.attendance import AttendanceRepository
from app.models.attendance import AttendanceRecord, AttendanceStatus


class AttendanceService:
    def __init__(self, repository: AttendanceRepository):
        self.repository = repository

    def check_in(self, tenant_id: uuid.UUID, employee_id: uuid.UUID, timestamp: datetime = None) -> AttendanceRecord:
        ts = timestamp or datetime.utcnow()
        day = ts.date()
        existing = self.repository.get_for_employee_date(employee_id, day)
        if existing and existing.check_in:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Already checked in today")
        if existing:
            existing.check_in = ts
            existing.status = AttendanceStatus.PRESENT
            return self.repository.update(existing)
        record = AttendanceRecord(
            tenant_id=tenant_id, employee_id=employee_id, date=day, check_in=ts, status=AttendanceStatus.PRESENT,
        )
        return self.repository.create(record)

    def check_out(self, employee_id: uuid.UUID, timestamp: datetime = None) -> AttendanceRecord:
        ts = timestamp or datetime.utcnow()
        day = ts.date()
        record = self.repository.get_for_employee_date(employee_id, day)
        if not record or not record.check_in:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Must check in before checking out")
        if record.check_out:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Already checked out today")
        record.check_out = ts
        return self.repository.update(record)

    def mark_on_leave(self, tenant_id: uuid.UUID, employee_id: uuid.UUID, day: date_cls) -> AttendanceRecord:
        """Called by LeaveService when an approved leave request covers this date."""
        existing = self.repository.get_for_employee_date(employee_id, day)
        if existing:
            existing.status = AttendanceStatus.ON_LEAVE
            return self.repository.update(existing)
        record = AttendanceRecord(
            tenant_id=tenant_id, employee_id=employee_id, date=day, status=AttendanceStatus.ON_LEAVE,
        )
        return self.repository.create(record)
