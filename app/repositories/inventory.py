import uuid
from typing import Optional, List

from sqlalchemy.orm import Session

from app.repositories.base import TenantRepository
from app.models.inventory import Warehouse, Product, StockItem, StockMovement


class WarehouseRepository(TenantRepository[Warehouse]):
    def __init__(self, db: Session, tenant_id: uuid.UUID):
        super().__init__(Warehouse, db, tenant_id)


class ProductRepository(TenantRepository[Product]):
    def __init__(self, db: Session, tenant_id: uuid.UUID):
        super().__init__(Product, db, tenant_id)

    def get_by_sku(self, sku: str) -> Optional[Product]:
        return (
            self.db.query(Product)
            .filter(Product.tenant_id == self.tenant_id, Product.sku == sku)
            .first()
        )

    def filtered_query(self, search: Optional[str] = None, is_active: Optional[bool] = None,
                        min_price: Optional[float] = None, max_price: Optional[float] = None):
        q = self.query()
        if search:
            pattern = f"%{search}%"
            q = q.filter((Product.name.ilike(pattern)) | (Product.sku.ilike(pattern)))
        if is_active is not None:
            q = q.filter(Product.is_active == is_active)
        if min_price is not None:
            q = q.filter(Product.unit_price >= min_price)
        if max_price is not None:
            q = q.filter(Product.unit_price <= max_price)
        return q.order_by(Product.name)


class StockItemRepository(TenantRepository[StockItem]):
    def __init__(self, db: Session, tenant_id: uuid.UUID):
        super().__init__(StockItem, db, tenant_id)

    def get_for_product_warehouse(self, product_id: uuid.UUID, warehouse_id: uuid.UUID) -> Optional[StockItem]:
        return (
            self.db.query(StockItem)
            .filter(
                StockItem.tenant_id == self.tenant_id,
                StockItem.product_id == product_id,
                StockItem.warehouse_id == warehouse_id,
            )
            .first()
        )

    def get_or_create(self, product_id: uuid.UUID, warehouse_id: uuid.UUID) -> StockItem:
        item = self.get_for_product_warehouse(product_id, warehouse_id)
        if item:
            return item
        item = StockItem(
            tenant_id=self.tenant_id, product_id=product_id, warehouse_id=warehouse_id, quantity_on_hand=0
        )
        return self.create(item)

    def list_by_warehouse(self, warehouse_id: uuid.UUID) -> List[StockItem]:
        return (
            self.db.query(StockItem)
            .filter(StockItem.tenant_id == self.tenant_id, StockItem.warehouse_id == warehouse_id)
            .all()
        )


class StockMovementRepository(TenantRepository[StockMovement]):
    def __init__(self, db: Session, tenant_id: uuid.UUID):
        super().__init__(StockMovement, db, tenant_id)

    def list_for_product(self, product_id: uuid.UUID) -> List[StockMovement]:
        return (
            self.db.query(StockMovement)
            .filter(StockMovement.tenant_id == self.tenant_id, StockMovement.product_id == product_id)
            .order_by(StockMovement.created_at.desc())
            .all()
        )
