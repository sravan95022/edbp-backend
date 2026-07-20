import uuid
from typing import Optional, List

from sqlalchemy.orm import Session

from app.repositories.base import TenantRepository
from app.models.leave import LeaveType, LeaveBalance, LeaveRequest


class LeaveTypeRepository(TenantRepository[LeaveType]):
    def __init__(self, db: Session, tenant_id: uuid.UUID):
        super().__init__(LeaveType, db, tenant_id)


class LeaveBalanceRepository(TenantRepository[LeaveBalance]):
    def __init__(self, db: Session, tenant_id: uuid.UUID):
        super().__init__(LeaveBalance, db, tenant_id)

    def get(self, employee_id: uuid.UUID, leave_type_id: uuid.UUID, year: int) -> Optional[LeaveBalance]:
        return (
            self.db.query(LeaveBalance)
            .filter(
                LeaveBalance.tenant_id == self.tenant_id,
                LeaveBalance.employee_id == employee_id,
                LeaveBalance.leave_type_id == leave_type_id,
                LeaveBalance.year == year,
            )
            .first()
        )

    def get_or_create(self, employee_id: uuid.UUID, leave_type_id: uuid.UUID, year: int,
                       default_days) -> LeaveBalance:
        bal = self.get(employee_id, leave_type_id, year)
        if bal:
            return bal
        bal = LeaveBalance(
            tenant_id=self.tenant_id, employee_id=employee_id, leave_type_id=leave_type_id,
            year=year, balance_days=default_days,
        )
        return self.create(bal)

    def list_for_employee(self, employee_id: uuid.UUID, year: int) -> List[LeaveBalance]:
        return (
            self.db.query(LeaveBalance)
            .filter(
                LeaveBalance.tenant_id == self.tenant_id,
                LeaveBalance.employee_id == employee_id,
                LeaveBalance.year == year,
            )
            .all()
        )


class LeaveRequestRepository(TenantRepository[LeaveRequest]):
    def __init__(self, db: Session, tenant_id: uuid.UUID):
        super().__init__(LeaveRequest, db, tenant_id)

    def list_for_employee(self, employee_id: uuid.UUID) -> List[LeaveRequest]:
        return (
            self.db.query(LeaveRequest)
            .filter(LeaveRequest.tenant_id == self.tenant_id, LeaveRequest.employee_id == employee_id)
            .all()
        )
