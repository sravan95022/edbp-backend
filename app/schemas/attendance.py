import uuid
from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel

from app.models.attendance import AttendanceStatus


class CheckInRequest(BaseModel):
    employee_id: uuid.UUID
    timestamp: Optional[datetime] = None  # defaults to now if omitted


class CheckOutRequest(BaseModel):
    employee_id: uuid.UUID
    timestamp: Optional[datetime] = None


class AttendanceOut(BaseModel):
    id: uuid.UUID
    employee_id: uuid.UUID
    date: date
    check_in: Optional[datetime]
    check_out: Optional[datetime]
    status: AttendanceStatus

    class Config:
        from_attributes = True
