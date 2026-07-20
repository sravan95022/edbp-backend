import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.pagination import PageParams, Page, paginate
from app.api.deps import get_current_tenant_id, require_permission
from app.repositories.billing import InvoiceRepository, PaymentRepository
from app.repositories.sales import SalesOrderRepository
from app.services.billing import InvoiceService, PaymentService
from app.models.billing import Invoice, InvoiceLine, Payment
from app.schemas.billing import (
    InvoiceCreate, InvoiceFromSalesOrderRequest, InvoiceOut, PaymentCreate, PaymentOut,
)

router = APIRouter(prefix="/billing", tags=["Billing"])


def _invoice_service(db: Session, tenant_id: uuid.UUID) -> InvoiceService:
    return InvoiceService(InvoiceRepository(db, tenant_id), SalesOrderRepository(db, tenant_id))


def _payment_service(db: Session, tenant_id: uuid.UUID) -> PaymentService:
    return PaymentService(PaymentRepository(db, tenant_id), InvoiceRepository(db, tenant_id))


@router.post("/invoices", response_model=InvoiceOut, status_code=201,
             dependencies=[Depends(require_permission("invoice:create"))])
def create_invoice(payload: InvoiceCreate, db: Session = Depends(get_db),
                    tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    lines = [InvoiceLine(tenant_id=tenant_id, **line.model_dump()) for line in payload.lines]
    invoice = Invoice(
        tenant_id=tenant_id, invoice_number=payload.invoice_number, customer_id=payload.customer_id,
        issue_date=payload.issue_date, due_date=payload.due_date, lines=lines,
    )
    return _invoice_service(db, tenant_id).create(invoice)


@router.post("/sales-orders/{so_id}/invoice", response_model=InvoiceOut, status_code=201,
             dependencies=[Depends(require_permission("invoice:create"))])
def create_invoice_from_sales_order(so_id: uuid.UUID, payload: InvoiceFromSalesOrderRequest,
                                     db: Session = Depends(get_db),
                                     tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    return _invoice_service(db, tenant_id).create_from_sales_order(
        tenant_id, so_id, payload.invoice_number, payload.issue_date, payload.due_date
    )


@router.get(
    "/invoices", response_model=Page[InvoiceOut],
    summary="List invoices",
    description="Paginated, filterable invoice listing. Filter by status and/or customer.",
)
def list_invoices(
    status: Optional[str] = None,
    customer_id: Optional[uuid.UUID] = None,
    page: PageParams = Depends(),
    db: Session = Depends(get_db),
    tenant_id: uuid.UUID = Depends(get_current_tenant_id),
):
    query = InvoiceRepository(db, tenant_id).filtered_query(status=status, customer_id=customer_id)
    return paginate(query, page, InvoiceOut)


@router.get("/invoices/{invoice_id}", response_model=InvoiceOut)
def get_invoice(invoice_id: uuid.UUID, db: Session = Depends(get_db),
                 tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    return _invoice_service(db, tenant_id).get_or_404(invoice_id)


@router.get("/customers/{customer_id}/invoices", response_model=List[InvoiceOut])
def list_customer_invoices(customer_id: uuid.UUID, db: Session = Depends(get_db),
                            tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    return InvoiceRepository(db, tenant_id).list_by_customer(customer_id)


@router.post("/invoices/{invoice_id}/payments", response_model=PaymentOut, status_code=201,
             dependencies=[Depends(require_permission("payment:create"))])
def record_payment(invoice_id: uuid.UUID, payload: PaymentCreate, db: Session = Depends(get_db),
                    tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    payment = Payment(tenant_id=tenant_id, **payload.model_dump())
    return _payment_service(db, tenant_id).record_payment(invoice_id, payment)
