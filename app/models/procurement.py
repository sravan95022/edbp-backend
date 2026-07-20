"""
Procurement module.

PurchaseOrder status flow: draft -> submitted -> approved -> received -> (closed)
                                                          \\-> cancelled
Receiving a PO (status -> received) is what triggers stock-in movements
via InventoryService — see services/procurement.py.
"""
import enum

from sqlalchemy import Column, String, ForeignKey, Numeric, Integer, Enum, Date, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import TenantBaseModel


class PurchaseOrderStatus(str, enum.Enum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    APPROVED = "approved"
    RECEIVED = "received"
    CANCELLED = "cancelled"


class Vendor(TenantBaseModel):
    __tablename__ = "vendors"

    name = Column(String(255), nullable=False)
    email = Column(String(255), nullable=True)
    phone = Column(String(30), nullable=True)
    address = Column(Text, nullable=True)


class PurchaseOrder(TenantBaseModel):
    __tablename__ = "purchase_orders"

    po_number = Column(String(50), nullable=False, index=True)
    vendor_id = Column(UUID(as_uuid=True), ForeignKey("vendors.id"), nullable=False, index=True)
    warehouse_id = Column(UUID(as_uuid=True), ForeignKey("warehouses.id"), nullable=False)
    status = Column(Enum(PurchaseOrderStatus), default=PurchaseOrderStatus.DRAFT, nullable=False)
    order_date = Column(Date, nullable=False)
    expected_date = Column(Date, nullable=True)

    lines = relationship("PurchaseOrderLine", back_populates="purchase_order", cascade="all, delete-orphan")


class PurchaseOrderLine(TenantBaseModel):
    __tablename__ = "purchase_order_lines"

    purchase_order_id = Column(UUID(as_uuid=True), ForeignKey("purchase_orders.id"), nullable=False, index=True)
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id"), nullable=False)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Numeric(14, 2), nullable=False)

    purchase_order = relationship("PurchaseOrder", back_populates="lines")
