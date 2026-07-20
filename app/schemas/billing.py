import uuid
from datetime import date
from decimal import Decimal
from typing import Optional, List
from pydantic import BaseModel, Field

from app.models.billing import InvoiceStatus, PaymentMethod


class InvoiceLineCreate(BaseModel):
    product_id: Optional[uuid.UUID] = None
    description: str = Field(..., min_length=1, max_length=255)
    quantity: int = Field(default=1, gt=0, description="Must be greater than zero")
    unit_price: Decimal = Field(..., ge=0, description="Must be zero or positive")


class InvoiceLineOut(BaseModel):
    id: uuid.UUID
    product_id: Optional[uuid.UUID]
    description: str
    quantity: int
    unit_price: Decimal

    class Config:
        from_attributes = True


class InvoiceCreate(BaseModel):
    invoice_number: str = Field(..., min_length=1, max_length=50)
    customer_id: uuid.UUID
    issue_date: date
    due_date: Optional[date] = None
    lines: List[InvoiceLineCreate] = Field(..., min_length=1, description="At least one line is required")


class InvoiceFromSalesOrderRequest(BaseModel):
    invoice_number: str
    issue_date: date
    due_date: Optional[date] = None


class InvoiceOut(BaseModel):
    id: uuid.UUID
    invoice_number: str
    customer_id: uuid.UUID
    sales_order_id: Optional[uuid.UUID]
    status: InvoiceStatus
    issue_date: date
    due_date: Optional[date]
    total_amount: Decimal
    amount_paid: Decimal
    lines: List[InvoiceLineOut]

    class Config:
        from_attributes = True


class PaymentCreate(BaseModel):
    amount: Decimal = Field(..., gt=0, description="Must be greater than zero")
    payment_date: date
    method: PaymentMethod
    reference: Optional[str] = None
    notes: Optional[str] = None


class PaymentOut(BaseModel):
    id: uuid.UUID
    invoice_id: uuid.UUID
    amount: Decimal
    payment_date: date
    method: PaymentMethod
    reference: Optional[str]

    class Config:
        from_attributes = True
