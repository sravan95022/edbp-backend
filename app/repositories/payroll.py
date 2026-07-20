import uuid
from typing import Optional, List

from sqlalchemy.orm import Session

from app.repositories.base import TenantRepository
from app.models.payroll import SalaryStructure, PayrollRun, Payslip


class SalaryStructureRepository(TenantRepository[SalaryStructure]):
    def __init__(self, db: Session, tenant_id: uuid.UUID):
        super().__init__(SalaryStructure, db, tenant_id)

    def get_latest_for_employee(self, employee_id: uuid.UUID) -> Optional[SalaryStructure]:
        return (
            self.db.query(SalaryStructure)
            .filter(SalaryStructure.tenant_id == self.tenant_id, SalaryStructure.employee_id == employee_id)
            .order_by(SalaryStructure.effective_date.desc())
            .first()
        )


class PayrollRunRepository(TenantRepository[PayrollRun]):
    def __init__(self, db: Session, tenant_id: uuid.UUID):
        super().__init__(PayrollRun, db, tenant_id)

    def get_for_period(self, year: int, month: int) -> Optional[PayrollRun]:
        return (
            self.db.query(PayrollRun)
            .filter(
                PayrollRun.tenant_id == self.tenant_id,
                PayrollRun.period_year == year,
                PayrollRun.period_month == month,
            )
            .first()
        )


class PayslipRepository(TenantRepository[Payslip]):
    def __init__(self, db: Session, tenant_id: uuid.UUID):
        super().__init__(Payslip, db, tenant_id)

    def list_for_run(self, payroll_run_id: uuid.UUID) -> List[Payslip]:
        return (
            self.db.query(Payslip)
            .filter(Payslip.tenant_id == self.tenant_id, Payslip.payroll_run_id == payroll_run_id)
            .all()
        )
