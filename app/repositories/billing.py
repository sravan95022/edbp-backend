import uuid
from typing import List, Optional

from sqlalchemy.orm import Session

from app.repositories.base import TenantRepository
from app.models.billing import Invoice, Payment


class InvoiceRepository(TenantRepository[Invoice]):
    def __init__(self, db: Session, tenant_id: uuid.UUID):
        super().__init__(Invoice, db, tenant_id)

    def list_by_customer(self, customer_id: uuid.UUID) -> List[Invoice]:
        return (
            self.db.query(Invoice)
            .filter(Invoice.tenant_id == self.tenant_id, Invoice.customer_id == customer_id)
            .all()
        )

    def filtered_query(self, status: Optional[str] = None, customer_id: Optional[uuid.UUID] = None):
        q = self.query()
        if status is not None:
            q = q.filter(Invoice.status == status)
        if customer_id is not None:
            q = q.filter(Invoice.customer_id == customer_id)
        return q.order_by(Invoice.issue_date.desc())


class PaymentRepository(TenantRepository[Payment]):
    def __init__(self, db: Session, tenant_id: uuid.UUID):
        super().__init__(Payment, db, tenant_id)

    def list_by_invoice(self, invoice_id: uuid.UUID) -> List[Payment]:
        return (
            self.db.query(Payment)
            .filter(Payment.tenant_id == self.tenant_id, Payment.invoice_id == invoice_id)
            .all()
        )
