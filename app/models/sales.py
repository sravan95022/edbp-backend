"""
Sales module.

SalesOrder status flow: draft -> confirmed -> fulfilled -> (invoiced, see Billing)
                                            \\-> cancelled
Confirming an order (status -> confirmed) checks stock availability and
triggers stock-out movements via InventoryService — see services/sales.py.
"""
import enum

from sqlalchemy import Column, String, ForeignKey, Numeric, Integer, Enum, Date
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import TenantBaseModel


class SalesOrderStatus(str, enum.Enum):
    DRAFT = "draft"
    CONFIRMED = "confirmed"
    FULFILLED = "fulfilled"
    CANCELLED = "cancelled"


class SalesOrder(TenantBaseModel):
    __tablename__ = "sales_orders"

    so_number = Column(String(50), nullable=False, index=True)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id"), nullable=False, index=True)
    warehouse_id = Column(UUID(as_uuid=True), ForeignKey("warehouses.id"), nullable=False)
    status = Column(Enum(SalesOrderStatus), default=SalesOrderStatus.DRAFT, nullable=False)
    order_date = Column(Date, nullable=False)

    lines = relationship("SalesOrderLine", back_populates="sales_order", cascade="all, delete-orphan")


class SalesOrderLine(TenantBaseModel):
    __tablename__ = "sales_order_lines"

    sales_order_id = Column(UUID(as_uuid=True), ForeignKey("sales_orders.id"), nullable=False, index=True)
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id"), nullable=False)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Numeric(14, 2), nullable=False)

    sales_order = relationship("SalesOrder", back_populates="lines")
