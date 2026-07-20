"""
Payroll module.

SalaryStructure holds the current compensation components per employee
(one active row at a time — simplistic; effective-dated history is a
future refinement). PayrollRun represents one pay period being processed;
running it generates a Payslip per active employee from their
SalaryStructure, netting off unpaid-leave deductions. This is intentionally
simple gross/deduction math — real statutory deductions (PF, ESI, TDS
slabs) belong in a dedicated compliance module later.
"""
import enum

from sqlalchemy import Column, ForeignKey, Numeric, Integer, Date, Enum, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID

from app.core.database import TenantBaseModel


class PayrollRunStatus(str, enum.Enum):
    DRAFT = "draft"
    PROCESSED = "processed"
    PAID = "paid"


class SalaryStructure(TenantBaseModel):
    __tablename__ = "salary_structures"

    employee_id = Column(UUID(as_uuid=True), ForeignKey("employees.id"), nullable=False, index=True)
    basic = Column(Numeric(12, 2), nullable=False)
    hra = Column(Numeric(12, 2), nullable=False, default=0)
    allowances = Column(Numeric(12, 2), nullable=False, default=0)
    effective_date = Column(Date, nullable=False)


class PayrollRun(TenantBaseModel):
    __tablename__ = "payroll_runs"
    __table_args__ = (UniqueConstraint("tenant_id", "period_year", "period_month", name="uq_payroll_period"),)

    period_year = Column(Integer, nullable=False)
    period_month = Column(Integer, nullable=False)  # 1-12
    status = Column(Enum(PayrollRunStatus), default=PayrollRunStatus.DRAFT, nullable=False)


class Payslip(TenantBaseModel):
    __tablename__ = "payslips"
    __table_args__ = (UniqueConstraint("tenant_id", "payroll_run_id", "employee_id", name="uq_payslip_run_employee"),)

    payroll_run_id = Column(UUID(as_uuid=True), ForeignKey("payroll_runs.id"), nullable=False, index=True)
    employee_id = Column(UUID(as_uuid=True), ForeignKey("employees.id"), nullable=False, index=True)
    gross_pay = Column(Numeric(12, 2), nullable=False)
    deductions = Column(Numeric(12, 2), nullable=False, default=0)
    net_pay = Column(Numeric(12, 2), nullable=False)
    days_present = Column(Numeric(5, 1), nullable=False, default=0)
    days_unpaid_leave = Column(Numeric(5, 1), nullable=False, default=0)
