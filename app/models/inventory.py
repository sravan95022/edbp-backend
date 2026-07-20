"""
Inventory module.

StockItem is the current on-hand quantity per (product, warehouse) pair —
it's a materialized balance, kept in sync by StockMovement records rather
than computed on the fly, so reads stay cheap even at scale.
StockMovement is the append-only ledger: every stock change (PO receipt,
SO fulfillment, manual adjustment) writes one row here. This gives a full
audit trail and lets StockItem be rebuilt from scratch if it ever drifts.
"""
import enum

from sqlalchemy import Column, String, ForeignKey, Numeric, Integer, Enum, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID

from app.core.database import TenantBaseModel


class MovementType(str, enum.Enum):
    PURCHASE_RECEIPT = "purchase_receipt"
    SALES_ISSUE = "sales_issue"
    ADJUSTMENT = "adjustment"
    TRANSFER = "transfer"


class Warehouse(TenantBaseModel):
    __tablename__ = "warehouses"

    name = Column(String(255), nullable=False)
    code = Column(String(50), nullable=False, index=True)
    address = Column(Text, nullable=True)


class Product(TenantBaseModel):
    __tablename__ = "products"

    sku = Column(String(100), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    unit_of_measure = Column(String(20), default="unit")  # "unit", "kg", "box"...
    unit_price = Column(Numeric(14, 2), nullable=False, default=0)
    reorder_level = Column(Integer, default=0)  # triggers low-stock alerts (Phase 5)


class StockItem(TenantBaseModel):
    __tablename__ = "stock_items"
    __table_args__ = (UniqueConstraint("tenant_id", "product_id", "warehouse_id", name="uq_stock_product_warehouse"),)

    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id"), nullable=False, index=True)
    warehouse_id = Column(UUID(as_uuid=True), ForeignKey("warehouses.id"), nullable=False, index=True)
    quantity_on_hand = Column(Integer, nullable=False, default=0)


class StockMovement(TenantBaseModel):
    __tablename__ = "stock_movements"

    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id"), nullable=False, index=True)
    warehouse_id = Column(UUID(as_uuid=True), ForeignKey("warehouses.id"), nullable=False, index=True)
    movement_type = Column(Enum(MovementType), nullable=False)
    quantity = Column(Integer, nullable=False)  # positive for IN, negative for OUT
    reference = Column(String(150), nullable=True)  # e.g. "PO-0001", "SO-0002"
    notes = Column(Text, nullable=True)
