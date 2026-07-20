import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.pagination import PageParams, Page, paginate
from app.api.deps import get_current_tenant_id, require_permission
from app.repositories.employee import EmployeeRepository
from app.services.employee import EmployeeService
from app.models.employee import Employee
from app.schemas.employee import EmployeeCreate, EmployeeUpdate, EmployeeOut

router = APIRouter(prefix="/employees", tags=["Employee"])


def _service(db: Session, tenant_id: uuid.UUID) -> EmployeeService:
    return EmployeeService(EmployeeRepository(db, tenant_id))


@router.post("", response_model=EmployeeOut, status_code=201,
             dependencies=[Depends(require_permission("employee:create"))])
def create_employee(payload: EmployeeCreate, db: Session = Depends(get_db),
                     tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    employee = Employee(tenant_id=tenant_id, **payload.model_dump())
    return _service(db, tenant_id).create(employee)


@router.get(
    "", response_model=Page[EmployeeOut],
    summary="List employees",
    description="Paginated, filterable employee listing. Filter by free-text "
                "search (name or employee code), department, or employment status.",
)
def list_employees(
    search: Optional[str] = None,
    department_id: Optional[uuid.UUID] = None,
    status: Optional[str] = None,
    page: PageParams = Depends(),
    db: Session = Depends(get_db),
    tenant_id: uuid.UUID = Depends(get_current_tenant_id),
):
    query = EmployeeRepository(db, tenant_id).filtered_query(search=search, department_id=department_id, status=status)
    return paginate(query, page, EmployeeOut)


@router.get("/{employee_id}", response_model=EmployeeOut)
def get_employee(employee_id: uuid.UUID, db: Session = Depends(get_db),
                  tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    return _service(db, tenant_id).get_or_404(employee_id)


@router.get("/{employee_id}/direct-reports", response_model=List[EmployeeOut])
def list_direct_reports(employee_id: uuid.UUID, db: Session = Depends(get_db),
                         tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    return EmployeeRepository(db, tenant_id).list_direct_reports(employee_id)


@router.patch("/{employee_id}", response_model=EmployeeOut,
              dependencies=[Depends(require_permission("employee:update"))])
def update_employee(employee_id: uuid.UUID, payload: EmployeeUpdate, db: Session = Depends(get_db),
                     tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    updates = payload.model_dump(exclude_unset=True)
    return _service(db, tenant_id).update(employee_id, updates)


@router.delete("/{employee_id}", status_code=204,
               dependencies=[Depends(require_permission("employee:delete"))])
def delete_employee(employee_id: uuid.UUID, db: Session = Depends(get_db),
                     tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    _service(db, tenant_id).delete(employee_id)
