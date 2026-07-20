import uuid
from decimal import Decimal
from calendar import monthrange

from fastapi import HTTPException, status

from app.repositories.payroll import SalaryStructureRepository, PayrollRunRepository, PayslipRepository
from app.repositories.employee import EmployeeRepository
from app.repositories.attendance import AttendanceRepository
from app.models.payroll import SalaryStructure, PayrollRun, Payslip, PayrollRunStatus
from app.models.attendance import AttendanceStatus


class SalaryStructureService:
    def __init__(self, repository: SalaryStructureRepository):
        self.repository = repository

    def set_for_employee(self, structure: SalaryStructure) -> SalaryStructure:
        return self.repository.create(structure)


class PayrollRunService:
    """
    Running payroll for a period generates one Payslip per active employee
    with a salary structure. Gross pay comes from the structure; net pay
    deducts a per-day rate for every day the employee's attendance shows
    unpaid absence (leave days already approved through LeaveService are
    NOT deducted here — only unmarked absences are, since approved leave
    is treated as paid time off in this baseline model).
    """

    def __init__(self, run_repo: PayrollRunRepository, payslip_repo: PayslipRepository,
                 salary_repo: SalaryStructureRepository, employee_repo: EmployeeRepository,
                 attendance_repo: AttendanceRepository):
        self.run_repo = run_repo
        self.payslip_repo = payslip_repo
        self.salary_repo = salary_repo
        self.employee_repo = employee_repo
        self.attendance_repo = attendance_repo

    def create_run(self, tenant_id: uuid.UUID, year: int, month: int) -> PayrollRun:
        if self.run_repo.get_for_period(year, month):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Payroll run for {year}-{month:02d} already exists")
        run = PayrollRun(tenant_id=tenant_id, period_year=year, period_month=month)
        return self.run_repo.create(run)

    def process(self, run_id: uuid.UUID) -> PayrollRun:
        run = self.run_repo.get(run_id)
        if not run:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payroll run not found")
        if run.status != PayrollRunStatus.DRAFT:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Cannot process run in status '{run.status}'")

        days_in_month = monthrange(run.period_year, run.period_month)[1]
        from datetime import date
        period_start = date(run.period_year, run.period_month, 1)
        period_end = date(run.period_year, run.period_month, days_in_month)

        employees = self.employee_repo.list(limit=10000)
        for emp in employees:
            structure = self.salary_repo.get_latest_for_employee(emp.id)
            if not structure:
                continue  # no salary structure defined yet — skip, don't fail the whole run

            gross = structure.basic + structure.hra + structure.allowances
            per_day_rate = gross / Decimal(days_in_month)

            records = self.attendance_repo.list_for_employee_range(emp.id, period_start, period_end)
            unpaid_absent_days = sum(
                1 for r in records if r.status == AttendanceStatus.ABSENT
            )
            present_days = sum(
                1 for r in records if r.status in (AttendanceStatus.PRESENT, AttendanceStatus.ON_LEAVE)
            )

            deductions = per_day_rate * Decimal(unpaid_absent_days)
            net_pay = gross - deductions

            payslip = Payslip(
                tenant_id=run.tenant_id, payroll_run_id=run.id, employee_id=emp.id,
                gross_pay=gross, deductions=deductions, net_pay=net_pay,
                days_present=Decimal(present_days), days_unpaid_leave=Decimal(unpaid_absent_days),
            )
            self.payslip_repo.create(payslip)

        run.status = PayrollRunStatus.PROCESSED
        return self.run_repo.update(run)

    def mark_paid(self, run_id: uuid.UUID) -> PayrollRun:
        run = self.run_repo.get(run_id)
        if not run:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payroll run not found")
        if run.status != PayrollRunStatus.PROCESSED:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Run must be processed before marking paid")
        run.status = PayrollRunStatus.PAID
        return self.run_repo.update(run)
