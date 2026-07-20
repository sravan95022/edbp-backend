import uuid
from datetime import date
from decimal import Decimal
from typing import Optional, List
from pydantic import BaseModel

from app.models.payroll import PayrollRunStatus


class SalaryStructureCreate(BaseModel):
    employee_id: uuid.UUID
    basic: Decimal
    hra: Decimal = Decimal("0")
    allowances: Decimal = Decimal("0")
    effective_date: date


class SalaryStructureOut(BaseModel):
    id: uuid.UUID
    employee_id: uuid.UUID
    basic: Decimal
    hra: Decimal
    allowances: Decimal
    effective_date: date

    class Config:
        from_attributes = True


class PayrollRunCreate(BaseModel):
    period_year: int
    period_month: int


class PayslipOut(BaseModel):
    id: uuid.UUID
    payroll_run_id: uuid.UUID
    employee_id: uuid.UUID
    gross_pay: Decimal
    deductions: Decimal
    net_pay: Decimal
    days_present: Decimal
    days_unpaid_leave: Decimal

    class Config:
        from_attributes = True


class PayrollRunOut(BaseModel):
    id: uuid.UUID
    period_year: int
    period_month: int
    status: PayrollRunStatus
    payslips: List[PayslipOut] = []

    class Config:
        from_attributes = True
