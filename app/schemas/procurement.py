import uuid
from datetime import date
from decimal import Decimal
from typing import Optional, List
from pydantic import BaseModel, Field

from app.models.procurement import PurchaseOrderStatus


class VendorCreate(BaseModel):
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None


class VendorOut(BaseModel):
    id: uuid.UUID
    name: str
    email: Optional[str]
    phone: Optional[str]
    address: Optional[str]
    is_active: bool

    class Config:
        from_attributes = True


class PurchaseOrderLineCreate(BaseModel):
    product_id: uuid.UUID
    quantity: int = Field(..., gt=0, description="Must be greater than zero")
    unit_price: Decimal = Field(..., ge=0, description="Must be zero or positive")


class PurchaseOrderLineOut(BaseModel):
    id: uuid.UUID
    product_id: uuid.UUID
    quantity: int
    unit_price: Decimal

    class Config:
        from_attributes = True


class PurchaseOrderCreate(BaseModel):
    po_number: str = Field(..., min_length=1, max_length=50)
    vendor_id: uuid.UUID
    warehouse_id: uuid.UUID
    order_date: date
    expected_date: Optional[date] = None
    lines: List[PurchaseOrderLineCreate] = Field(..., min_length=1, description="At least one line is required")


class PurchaseOrderOut(BaseModel):
    id: uuid.UUID
    po_number: str
    vendor_id: uuid.UUID
    warehouse_id: uuid.UUID
    status: PurchaseOrderStatus
    order_date: date
    expected_date: Optional[date]
    lines: List[PurchaseOrderLineOut]

    class Config:
        from_attributes = True
