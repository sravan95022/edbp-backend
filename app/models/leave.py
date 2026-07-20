"""
Leave module.

LeaveBalance is one row per (employee, leave_type, year) — the materialized
remaining-days count, decremented atomically when a LeaveRequest is
approved (see services/leave.py). LeaveRequest.days_count is computed at
request time from start/end date (inclusive, simple calendar-day count —
holiday/weekend exclusion is a future refinement).
"""
import enum

from sqlalchemy import Column, String, ForeignKey, Integer, Numeric, Date, Enum, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID

from app.core.database import TenantBaseModel


class LeaveRequestStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELLED = "cancelled"


class LeaveType(TenantBaseModel):
    __tablename__ = "leave_types"

    name = Column(String(100), nullable=False)  # "Casual Leave", "Sick Leave", "Earned Leave"
    default_days_per_year = Column(Integer, nullable=False, default=12)


class LeaveBalance(TenantBaseModel):
    __tablename__ = "leave_balances"
    __table_args__ = (
        UniqueConstraint("tenant_id", "employee_id", "leave_type_id", "year", name="uq_leave_balance"),
    )

    employee_id = Column(UUID(as_uuid=True), ForeignKey("employees.id"), nullable=False, index=True)
    leave_type_id = Column(UUID(as_uuid=True), ForeignKey("leave_types.id"), nullable=False, index=True)
    year = Column(Integer, nullable=False)
    balance_days = Column(Numeric(5, 1), nullable=False, default=0)


class LeaveRequest(TenantBaseModel):
    __tablename__ = "leave_requests"

    employee_id = Column(UUID(as_uuid=True), ForeignKey("employees.id"), nullable=False, index=True)
    leave_type_id = Column(UUID(as_uuid=True), ForeignKey("leave_types.id"), nullable=False, index=True)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    days_count = Column(Numeric(5, 1), nullable=False)
    status = Column(Enum(LeaveRequestStatus), default=LeaveRequestStatus.PENDING, nullable=False)
    reason = Column(Text, nullable=True)
    approved_by_id = Column(UUID(as_uuid=True), ForeignKey("employees.id"), nullable=True)
