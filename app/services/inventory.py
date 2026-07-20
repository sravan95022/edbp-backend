import uuid

from fastapi import HTTPException, status

from app.services.base import BaseService
from app.core.cache import Cache
from app.repositories.inventory import (
    WarehouseRepository, ProductRepository, StockItemRepository, StockMovementRepository,
)
from app.models.inventory import Warehouse, Product, StockMovement, MovementType


class WarehouseService(BaseService[Warehouse]):
    def __init__(self, repository: WarehouseRepository):
        super().__init__(repository)


class ProductService(BaseService[Product]):
    """
    Product reads are cache-aside: get_or_404 and list check the cache
    first (60s TTL — products change rarely relative to how often they're
    read in SO/PO lines), fall through to the repository on miss, and
    every write invalidates the whole product namespace for the tenant
    rather than trying to patch individual keys.
    """

    CACHE_NAMESPACE = "products"
    CACHE_TTL_SECONDS = 60

    def __init__(self, repository: ProductRepository, cache: Cache = None):
        super().__init__(repository)
        self.repository: ProductRepository = repository
        self.cache = cache or Cache()

    def before_create(self, obj: Product) -> None:
        if self.repository.get_by_sku(obj.sku):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"SKU '{obj.sku}' already exists")

    def create(self, obj: Product) -> Product:
        created = super().create(obj)
        self.cache.invalidate_namespace(obj.tenant_id, self.CACHE_NAMESPACE)
        return created

    def update(self, id, updates: dict) -> Product:
        obj = self.repository.get(id)  # always fresh from DB, never cache -- must be session-attached to persist
        if not obj:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resource not found")
        for field, value in updates.items():
            setattr(obj, field, value)
        updated = self.repository.update(obj)
        self.cache.invalidate_namespace(updated.tenant_id, self.CACHE_NAMESPACE)
        return updated

    def get_or_404(self, id):
        cached = self.cache.get_json(self.repository.tenant_id, self.CACHE_NAMESPACE, str(id))
        if cached is not None:
            return Product(**cached)
        product = super().get_or_404(id)
        self._cache_product(product)
        return product

    def _cache_product(self, product: Product) -> None:
        payload = {
            "id": product.id, "tenant_id": product.tenant_id, "sku": product.sku, "name": product.name,
            "description": product.description, "unit_of_measure": product.unit_of_measure,
            "unit_price": product.unit_price, "reorder_level": product.reorder_level,
            "is_active": product.is_active, "created_at": product.created_at, "updated_at": product.updated_at,
        }
        self.cache.set_json(product.tenant_id, self.CACHE_NAMESPACE, str(product.id), payload, self.CACHE_TTL_SECONDS)

    def delete(self, id) -> None:
        obj = self.repository.get(id)  # fresh from DB -- see update() for why cache is never used here
        if not obj:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resource not found")
        self.repository.soft_delete(obj)
        self.cache.invalidate_namespace(obj.tenant_id, self.CACHE_NAMESPACE)


class InventoryService:
    """
    Central place stock is mutated. PurchaseOrderService and SalesOrderService
    call into this rather than touching StockItem directly, so every stock
    change always produces a matching StockMovement audit row.
    """

    def __init__(self, stock_item_repo: StockItemRepository, movement_repo: StockMovementRepository):
        self.stock_item_repo = stock_item_repo
        self.movement_repo = movement_repo

    def receive_stock(self, tenant_id: uuid.UUID, product_id: uuid.UUID, warehouse_id: uuid.UUID,
                       quantity: int, reference: str) -> None:
        if quantity <= 0:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Quantity must be positive")
        item = self.stock_item_repo.get_or_create(product_id, warehouse_id)
        item.quantity_on_hand += quantity
        self.stock_item_repo.update(item)
        self.movement_repo.create(StockMovement(
            tenant_id=tenant_id, product_id=product_id, warehouse_id=warehouse_id,
            movement_type=MovementType.PURCHASE_RECEIPT, quantity=quantity, reference=reference,
        ))

    def issue_stock(self, tenant_id: uuid.UUID, product_id: uuid.UUID, warehouse_id: uuid.UUID,
                     quantity: int, reference: str) -> None:
        if quantity <= 0:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Quantity must be positive")
        item = self.stock_item_repo.get_or_create(product_id, warehouse_id)
        if item.quantity_on_hand < quantity:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Insufficient stock: have {item.quantity_on_hand}, need {quantity}",
            )
        item.quantity_on_hand -= quantity
        self.stock_item_repo.update(item)
        self.movement_repo.create(StockMovement(
            tenant_id=tenant_id, product_id=product_id, warehouse_id=warehouse_id,
            movement_type=MovementType.SALES_ISSUE, quantity=-quantity, reference=reference,
        ))

    def adjust_stock(self, tenant_id: uuid.UUID, product_id: uuid.UUID, warehouse_id: uuid.UUID,
                      quantity_delta: int, notes: str = None) -> None:
        item = self.stock_item_repo.get_or_create(product_id, warehouse_id)
        new_qty = item.quantity_on_hand + quantity_delta
        if new_qty < 0:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Adjustment would result in negative stock")
        item.quantity_on_hand = new_qty
        self.stock_item_repo.update(item)
        self.movement_repo.create(StockMovement(
            tenant_id=tenant_id, product_id=product_id, warehouse_id=warehouse_id,
            movement_type=MovementType.ADJUSTMENT, quantity=quantity_delta, reference="manual", notes=notes,
        ))
