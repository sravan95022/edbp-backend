import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.pagination import PageParams, Page, paginate
from app.api.deps import get_current_tenant_id, require_permission
from app.repositories.inventory import (
    WarehouseRepository, ProductRepository, StockItemRepository, StockMovementRepository,
)
from app.services.inventory import WarehouseService, ProductService, InventoryService
from app.models.inventory import Warehouse, Product
from app.schemas.inventory import (
    WarehouseCreate, WarehouseOut, ProductCreate, ProductUpdate, ProductOut,
    StockItemOut, StockAdjustmentRequest,
)

router = APIRouter(prefix="/inventory", tags=["Inventory"])


def _inventory_service(db: Session, tenant_id: uuid.UUID) -> InventoryService:
    return InventoryService(StockItemRepository(db, tenant_id), StockMovementRepository(db, tenant_id))


@router.post("/warehouses", response_model=WarehouseOut, status_code=201,
             dependencies=[Depends(require_permission("warehouse:create"))])
def create_warehouse(payload: WarehouseCreate, db: Session = Depends(get_db),
                      tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    warehouse = Warehouse(tenant_id=tenant_id, **payload.model_dump())
    return WarehouseService(WarehouseRepository(db, tenant_id)).create(warehouse)


@router.get("/warehouses", response_model=List[WarehouseOut])
def list_warehouses(db: Session = Depends(get_db), tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    return WarehouseService(WarehouseRepository(db, tenant_id)).list()


@router.post("/products", response_model=ProductOut, status_code=201,
             dependencies=[Depends(require_permission("product:create"))])
def create_product(payload: ProductCreate, db: Session = Depends(get_db),
                    tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    product = Product(tenant_id=tenant_id, **payload.model_dump())
    return ProductService(ProductRepository(db, tenant_id)).create(product)


@router.get(
    "/products", response_model=Page[ProductOut],
    summary="List products",
    description="Paginated, filterable product listing. Filter by free-text "
                "search (matches name or SKU), active status, and price range.",
)
def list_products(
    search: Optional[str] = None,
    is_active: Optional[bool] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    page: PageParams = Depends(),
    db: Session = Depends(get_db),
    tenant_id: uuid.UUID = Depends(get_current_tenant_id),
):
    query = ProductRepository(db, tenant_id).filtered_query(
        search=search, is_active=is_active, min_price=min_price, max_price=max_price,
    )
    return paginate(query, page, ProductOut)


@router.get("/products/{product_id}", response_model=ProductOut)
def get_product(product_id: uuid.UUID, db: Session = Depends(get_db),
                 tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    return ProductService(ProductRepository(db, tenant_id)).get_or_404(product_id)


@router.patch("/products/{product_id}", response_model=ProductOut,
              dependencies=[Depends(require_permission("product:update"))])
def update_product(product_id: uuid.UUID, payload: ProductUpdate, db: Session = Depends(get_db),
                    tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    updates = payload.model_dump(exclude_unset=True)
    return ProductService(ProductRepository(db, tenant_id)).update(product_id, updates)


@router.get("/warehouses/{warehouse_id}/stock", response_model=List[StockItemOut])
def list_warehouse_stock(warehouse_id: uuid.UUID, db: Session = Depends(get_db),
                          tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    return StockItemRepository(db, tenant_id).list_by_warehouse(warehouse_id)


@router.post("/stock/adjust", response_model=StockItemOut,
             dependencies=[Depends(require_permission("stock:adjust"))])
def adjust_stock(payload: StockAdjustmentRequest, db: Session = Depends(get_db),
                  tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    service = _inventory_service(db, tenant_id)
    service.adjust_stock(tenant_id, payload.product_id, payload.warehouse_id, payload.quantity_delta, payload.notes)
    return StockItemRepository(db, tenant_id).get_for_product_warehouse(payload.product_id, payload.warehouse_id)
