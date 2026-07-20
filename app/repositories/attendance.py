import uuid
from datetime import date
from typing import Optional, List

from sqlalchemy.orm import Session

from app.repositories.base import TenantRepository
from app.models.attendance import AttendanceRecord


class AttendanceRepository(TenantRepository[AttendanceRecord]):
    def __init__(self, db: Session, tenant_id: uuid.UUID):
        super().__init__(AttendanceRecord, db, tenant_id)

    def get_for_employee_date(self, employee_id: uuid.UUID, day: date) -> Optional[AttendanceRecord]:
        return (
            self.db.query(AttendanceRecord)
            .filter(
                AttendanceRecord.tenant_id == self.tenant_id,
                AttendanceRecord.employee_id == employee_id,
                AttendanceRecord.date == day,
            )
            .first()
        )

    def list_for_employee_range(self, employee_id: uuid.UUID, start: date, end: date) -> List[AttendanceRecord]:
        return (
            self.db.query(AttendanceRecord)
            .filter(
                AttendanceRecord.tenant_id == self.tenant_id,
                AttendanceRecord.employee_id == employee_id,
                AttendanceRecord.date >= start,
                AttendanceRecord.date <= end,
            )
            .order_by(AttendanceRecord.date)
            .all()
        )
