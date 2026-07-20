import uuid
from typing import Optional

from sqlalchemy.orm import Session

from app.repositories.base import TenantRepository
from app.models.procurement import Vendor, PurchaseOrder


class VendorRepository(TenantRepository[Vendor]):
    def __init__(self, db: Session, tenant_id: uuid.UUID):
        super().__init__(Vendor, db, tenant_id)


class PurchaseOrderRepository(TenantRepository[PurchaseOrder]):
    def __init__(self, db: Session, tenant_id: uuid.UUID):
        super().__init__(PurchaseOrder, db, tenant_id)

    def get_by_number(self, po_number: str) -> Optional[PurchaseOrder]:
        return (
            self.db.query(PurchaseOrder)
            .filter(PurchaseOrder.tenant_id == self.tenant_id, PurchaseOrder.po_number == po_number)
            .first()
        )

    def filtered_query(self, status: Optional[str] = None, vendor_id: Optional[uuid.UUID] = None):
        q = self.query()
        if status is not None:
            q = q.filter(PurchaseOrder.status == status)
        if vendor_id is not None:
            q = q.filter(PurchaseOrder.vendor_id == vendor_id)
        return q.order_by(PurchaseOrder.order_date.desc())
