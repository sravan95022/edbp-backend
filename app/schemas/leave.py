import uuid
from datetime import date
from decimal import Decimal
from typing import Optional
from pydantic import BaseModel, Field, model_validator

from app.models.leave import LeaveRequestStatus


class LeaveTypeCreate(BaseModel):
    name: str
    default_days_per_year: int = 12


class LeaveTypeOut(BaseModel):
    id: uuid.UUID
    name: str
    default_days_per_year: int
    is_active: bool

    class Config:
        from_attributes = True


class LeaveBalanceOut(BaseModel):
    id: uuid.UUID
    employee_id: uuid.UUID
    leave_type_id: uuid.UUID
    year: int
    balance_days: Decimal

    class Config:
        from_attributes = True


class LeaveRequestCreate(BaseModel):
    employee_id: uuid.UUID
    leave_type_id: uuid.UUID
    start_date: date
    end_date: date
    reason: Optional[str] = None

    @model_validator(mode="after")
    def end_not_before_start(self):
        if self.end_date < self.start_date:
            raise ValueError("end_date cannot be before start_date")
        return self


class LeaveRequestOut(BaseModel):
    id: uuid.UUID
    employee_id: uuid.UUID
    leave_type_id: uuid.UUID
    start_date: date
    end_date: date
    days_count: Decimal
    status: LeaveRequestStatus
    reason: Optional[str]
    approved_by_id: Optional[uuid.UUID]

    class Config:
        from_attributes = True
