import uuid
from typing import Optional, List

from sqlalchemy.orm import Session

from app.repositories.base import TenantRepository
from app.models.employee import Employee


class EmployeeRepository(TenantRepository[Employee]):
    def __init__(self, db: Session, tenant_id: uuid.UUID):
        super().__init__(Employee, db, tenant_id)

    def get_by_code(self, employee_code: str) -> Optional[Employee]:
        return (
            self.db.query(Employee)
            .filter(Employee.tenant_id == self.tenant_id, Employee.employee_code == employee_code)
            .first()
        )

    def list_by_department(self, department_id: uuid.UUID) -> List[Employee]:
        return (
            self.db.query(Employee)
            .filter(Employee.tenant_id == self.tenant_id, Employee.department_id == department_id)
            .all()
        )

    def list_direct_reports(self, manager_id: uuid.UUID) -> List[Employee]:
        return (
            self.db.query(Employee)
            .filter(Employee.tenant_id == self.tenant_id, Employee.manager_id == manager_id)
            .all()
        )

    def filtered_query(self, search: Optional[str] = None, department_id: Optional[uuid.UUID] = None,
                        status: Optional[str] = None):
        q = self.query()
        if search:
            pattern = f"%{search}%"
            q = q.filter((Employee.full_name.ilike(pattern)) | (Employee.employee_code.ilike(pattern)))
        if department_id is not None:
            q = q.filter(Employee.department_id == department_id)
        if status is not None:
            q = q.filter(Employee.status == status)
        return q.order_by(Employee.full_name)
