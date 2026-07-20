"""
Attendance module.

One AttendanceRecord per (employee, date). check_in/check_out are
timestamps; status is derived (present/absent/half_day/on_leave) rather
than freely settable in most flows — see services/attendance.py.
"""
import enum

from sqlalchemy import Column, ForeignKey, Date, DateTime, Enum, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID

from app.core.database import TenantBaseModel


class AttendanceStatus(str, enum.Enum):
    PRESENT = "present"
    ABSENT = "absent"
    HALF_DAY = "half_day"
    ON_LEAVE = "on_leave"


class AttendanceRecord(TenantBaseModel):
    __tablename__ = "attendance_records"
    __table_args__ = (UniqueConstraint("tenant_id", "employee_id", "date", name="uq_attendance_employee_date"),)

    employee_id = Column(UUID(as_uuid=True), ForeignKey("employees.id"), nullable=False, index=True)
    date = Column(Date, nullable=False, index=True)
    check_in = Column(DateTime, nullable=True)
    check_out = Column(DateTime, nullable=True)
    status = Column(Enum(AttendanceStatus), default=AttendanceStatus.PRESENT, nullable=False)
