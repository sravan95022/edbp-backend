import uuid
from decimal import Decimal

from fastapi import HTTPException, status

from app.services.base import BaseService
from app.repositories.billing import InvoiceRepository, PaymentRepository
from app.repositories.sales import SalesOrderRepository
from app.models.billing import Invoice, InvoiceLine, Payment, InvoiceStatus


class InvoiceService(BaseService[Invoice]):
    def __init__(self, repository: InvoiceRepository, sales_order_repo: SalesOrderRepository):
        super().__init__(repository)
        self.repository: InvoiceRepository = repository
        self.sales_order_repo = sales_order_repo

    def before_create(self, obj: Invoice) -> None:
        obj.total_amount = sum((line.quantity * line.unit_price for line in obj.lines), Decimal("0"))

    def create_from_sales_order(self, tenant_id: uuid.UUID, sales_order_id: uuid.UUID,
                                 invoice_number: str, issue_date, due_date) -> Invoice:
        so = self.sales_order_repo.get(sales_order_id)
        if not so:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sales order not found")

        lines = [
            InvoiceLine(
                tenant_id=tenant_id, product_id=line.product_id,
                description=f"Product {line.product_id}", quantity=line.quantity, unit_price=line.unit_price,
            )
            for line in so.lines
        ]
        invoice = Invoice(
            tenant_id=tenant_id, invoice_number=invoice_number, customer_id=so.customer_id,
            sales_order_id=so.id, issue_date=issue_date, due_date=due_date,
            status=InvoiceStatus.SENT, lines=lines,
        )
        return self.create(invoice)


class PaymentService:
    def __init__(self, payment_repo: PaymentRepository, invoice_repo: InvoiceRepository):
        self.payment_repo = payment_repo
        self.invoice_repo = invoice_repo

    def record_payment(self, invoice_id: uuid.UUID, payment: Payment) -> Payment:
        invoice = self.invoice_repo.get(invoice_id)
        if not invoice:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found")
        if invoice.status == InvoiceStatus.CANCELLED:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Cannot pay a cancelled invoice")

        remaining = invoice.total_amount - invoice.amount_paid
        if payment.amount > remaining:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Payment of {payment.amount} exceeds remaining balance of {remaining}",
            )

        payment.invoice_id = invoice_id
        created = self.payment_repo.create(payment)

        invoice.amount_paid += payment.amount
        invoice.status = InvoiceStatus.PAID if invoice.amount_paid >= invoice.total_amount else InvoiceStatus.PARTIALLY_PAID
        self.invoice_repo.update(invoice)

        return created
