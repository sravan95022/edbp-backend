import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.pagination import PageParams, Page, paginate
from app.api.deps import get_current_tenant_id, require_permission
from app.repositories.sales import SalesOrderRepository
from app.repositories.inventory import StockItemRepository, StockMovementRepository
from app.services.sales import SalesOrderService
from app.services.inventory import InventoryService
from app.models.sales import SalesOrder, SalesOrderLine
from app.schemas.sales import SalesOrderCreate, SalesOrderOut

router = APIRouter(prefix="/sales", tags=["Sales"])


def _so_service(db: Session, tenant_id: uuid.UUID) -> SalesOrderService:
    inventory_service = InventoryService(StockItemRepository(db, tenant_id), StockMovementRepository(db, tenant_id))
    return SalesOrderService(SalesOrderRepository(db, tenant_id), inventory_service)


@router.post("/orders", response_model=SalesOrderOut, status_code=201,
             dependencies=[Depends(require_permission("sales_order:create"))])
def create_sales_order(payload: SalesOrderCreate, db: Session = Depends(get_db),
                        tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    lines = [SalesOrderLine(tenant_id=tenant_id, **line.model_dump()) for line in payload.lines]
    so = SalesOrder(
        tenant_id=tenant_id,
        so_number=payload.so_number, customer_id=payload.customer_id, warehouse_id=payload.warehouse_id,
        order_date=payload.order_date, lines=lines,
    )
    return _so_service(db, tenant_id).create(so)


@router.get(
    "/orders", response_model=Page[SalesOrderOut],
    summary="List sales orders",
    description="Paginated, filterable sales order listing. Filter by status and/or customer.",
)
def list_sales_orders(
    status: Optional[str] = None,
    customer_id: Optional[uuid.UUID] = None,
    page: PageParams = Depends(),
    db: Session = Depends(get_db),
    tenant_id: uuid.UUID = Depends(get_current_tenant_id),
):
    query = SalesOrderRepository(db, tenant_id).filtered_query(status=status, customer_id=customer_id)
    return paginate(query, page, SalesOrderOut)


@router.get("/orders/{so_id}", response_model=SalesOrderOut)
def get_sales_order(so_id: uuid.UUID, db: Session = Depends(get_db),
                     tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    return _so_service(db, tenant_id).get_or_404(so_id)


@router.post("/orders/{so_id}/confirm", response_model=SalesOrderOut,
             dependencies=[Depends(require_permission("sales_order:confirm"))])
def confirm_sales_order(so_id: uuid.UUID, db: Session = Depends(get_db),
                         tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    return _so_service(db, tenant_id).confirm(so_id)


@router.post("/orders/{so_id}/cancel", response_model=SalesOrderOut,
             dependencies=[Depends(require_permission("sales_order:cancel"))])
def cancel_sales_order(so_id: uuid.UUID, db: Session = Depends(get_db),
                        tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    return _so_service(db, tenant_id).cancel(so_id)
