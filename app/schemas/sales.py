import uuid
from datetime import date
from decimal import Decimal
from typing import Optional, List
from pydantic import BaseModel, Field

from app.models.sales import SalesOrderStatus


class SalesOrderLineCreate(BaseModel):
    product_id: uuid.UUID
    quantity: int = Field(..., gt=0, description="Must be greater than zero")
    unit_price: Decimal = Field(..., ge=0, description="Must be zero or positive")


class SalesOrderLineOut(BaseModel):
    id: uuid.UUID
    product_id: uuid.UUID
    quantity: int
    unit_price: Decimal

    class Config:
        from_attributes = True


class SalesOrderCreate(BaseModel):
    so_number: str = Field(..., min_length=1, max_length=50)
    customer_id: uuid.UUID
    warehouse_id: uuid.UUID
    order_date: date
    lines: List[SalesOrderLineCreate] = Field(..., min_length=1, description="At least one line is required")


class SalesOrderOut(BaseModel):
    id: uuid.UUID
    so_number: str
    customer_id: uuid.UUID
    warehouse_id: uuid.UUID
    status: SalesOrderStatus
    order_date: date
    lines: List[SalesOrderLineOut]

    class Config:
        from_attributes = True
