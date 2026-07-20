import uuid
from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.api.deps import get_current_tenant_id, require_permission
from app.repositories.payroll import SalaryStructureRepository, PayrollRunRepository, PayslipRepository
from app.repositories.employee import EmployeeRepository
from app.repositories.attendance import AttendanceRepository
from app.services.payroll import SalaryStructureService, PayrollRunService
from app.models.payroll import SalaryStructure
from app.schemas.payroll import (
    SalaryStructureCreate, SalaryStructureOut, PayrollRunCreate, PayrollRunOut, PayslipOut,
)

router = APIRouter(prefix="/payroll", tags=["Payroll"])


def _run_service(db: Session, tenant_id: uuid.UUID) -> PayrollRunService:
    return PayrollRunService(
        PayrollRunRepository(db, tenant_id), PayslipRepository(db, tenant_id),
        SalaryStructureRepository(db, tenant_id), EmployeeRepository(db, tenant_id),
        AttendanceRepository(db, tenant_id),
    )


@router.post("/salary-structures", response_model=SalaryStructureOut, status_code=201,
             dependencies=[Depends(require_permission("salary_structure:create"))])
def create_salary_structure(payload: SalaryStructureCreate, db: Session = Depends(get_db),
                             tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    structure = SalaryStructure(tenant_id=tenant_id, **payload.model_dump())
    return SalaryStructureService(SalaryStructureRepository(db, tenant_id)).set_for_employee(structure)


@router.post("/runs", response_model=PayrollRunOut, status_code=201,
             dependencies=[Depends(require_permission("payroll_run:create"))])
def create_payroll_run(payload: PayrollRunCreate, db: Session = Depends(get_db),
                        tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    return _run_service(db, tenant_id).create_run(tenant_id, payload.period_year, payload.period_month)


@router.post("/runs/{run_id}/process", response_model=PayrollRunOut,
             dependencies=[Depends(require_permission("payroll_run:process"))])
def process_payroll_run(run_id: uuid.UUID, db: Session = Depends(get_db),
                         tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    return _run_service(db, tenant_id).process(run_id)


@router.post("/runs/{run_id}/mark-paid", response_model=PayrollRunOut,
             dependencies=[Depends(require_permission("payroll_run:pay"))])
def mark_payroll_run_paid(run_id: uuid.UUID, db: Session = Depends(get_db),
                           tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    return _run_service(db, tenant_id).mark_paid(run_id)


@router.get("/runs/{run_id}/payslips", response_model=List[PayslipOut])
def list_payslips(run_id: uuid.UUID, db: Session = Depends(get_db),
                   tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    return PayslipRepository(db, tenant_id).list_for_run(run_id)
