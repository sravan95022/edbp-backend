import uuid
from typing import Optional

from sqlalchemy.orm import Session

from app.repositories.base import TenantRepository
from app.models.sales import SalesOrder


class SalesOrderRepository(TenantRepository[SalesOrder]):
    def __init__(self, db: Session, tenant_id: uuid.UUID):
        super().__init__(SalesOrder, db, tenant_id)

    def get_by_number(self, so_number: str) -> Optional[SalesOrder]:
        return (
            self.db.query(SalesOrder)
            .filter(SalesOrder.tenant_id == self.tenant_id, SalesOrder.so_number == so_number)
            .first()
        )

    def filtered_query(self, status: Optional[str] = None, customer_id: Optional[uuid.UUID] = None):
        q = self.query()
        if status is not None:
            q = q.filter(SalesOrder.status == status)
        if customer_id is not None:
            q = q.filter(SalesOrder.customer_id == customer_id)
        return q.order_by(SalesOrder.order_date.desc())
