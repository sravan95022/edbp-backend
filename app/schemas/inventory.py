import uuid
from decimal import Decimal
from typing import Optional
from pydantic import BaseModel, Field


class WarehouseCreate(BaseModel):
    name: str
    code: str
    address: Optional[str] = None


class WarehouseOut(BaseModel):
    id: uuid.UUID
    name: str
    code: str
    address: Optional[str]
    is_active: bool

    class Config:
        from_attributes = True


class ProductCreate(BaseModel):
    sku: str = Field(..., min_length=1, max_length=100)
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    unit_of_measure: str = "unit"
    unit_price: Decimal = Field(default=Decimal("0"), ge=0, description="Must be zero or positive")
    reorder_level: int = Field(default=0, ge=0, description="Must be zero or positive")


class ProductUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    description: Optional[str] = None
    unit_price: Optional[Decimal] = Field(default=None, ge=0)
    reorder_level: Optional[int] = Field(default=None, ge=0)


class ProductOut(BaseModel):
    id: uuid.UUID
    sku: str
    name: str
    description: Optional[str]
    unit_of_measure: str
    unit_price: Decimal
    reorder_level: int
    is_active: bool

    class Config:
        from_attributes = True


class StockItemOut(BaseModel):
    id: uuid.UUID
    product_id: uuid.UUID
    warehouse_id: uuid.UUID
    quantity_on_hand: int

    class Config:
        from_attributes = True


class StockAdjustmentRequest(BaseModel):
    product_id: uuid.UUID
    warehouse_id: uuid.UUID
    quantity_delta: int  # positive to add, negative to remove
    notes: Optional[str] = None
