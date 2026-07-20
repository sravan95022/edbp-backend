import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.pagination import PageParams, Page, paginate
from app.api.deps import get_current_tenant_id, get_current_user, require_permission
from app.models.identity import User
from app.repositories.procurement import VendorRepository, PurchaseOrderRepository
from app.repositories.inventory import StockItemRepository, StockMovementRepository
from app.repositories.platform import AuditLogRepository
from app.services.procurement import VendorService, PurchaseOrderService
from app.services.inventory import InventoryService
from app.services.audit import AuditService
from app.models.procurement import Vendor, PurchaseOrder, PurchaseOrderLine
from app.schemas.procurement import VendorCreate, VendorOut, PurchaseOrderCreate, PurchaseOrderOut

router = APIRouter(prefix="/procurement", tags=["Procurement"])


def _po_service(db: Session, tenant_id: uuid.UUID) -> PurchaseOrderService:
    inventory_service = InventoryService(StockItemRepository(db, tenant_id), StockMovementRepository(db, tenant_id))
    return PurchaseOrderService(PurchaseOrderRepository(db, tenant_id), inventory_service)


@router.post("/vendors", response_model=VendorOut, status_code=201,
             dependencies=[Depends(require_permission("vendor:create"))])
def create_vendor(payload: VendorCreate, db: Session = Depends(get_db),
                   tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    vendor = Vendor(tenant_id=tenant_id, **payload.model_dump())
    return VendorService(VendorRepository(db, tenant_id)).create(vendor)


@router.get("/vendors", response_model=List[VendorOut])
def list_vendors(db: Session = Depends(get_db), tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    return VendorService(VendorRepository(db, tenant_id)).list()


@router.post("/purchase-orders", response_model=PurchaseOrderOut, status_code=201,
             dependencies=[Depends(require_permission("purchase_order:create"))])
def create_purchase_order(payload: PurchaseOrderCreate, db: Session = Depends(get_db),
                           tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    lines = [PurchaseOrderLine(tenant_id=tenant_id, **line.model_dump()) for line in payload.lines]
    po = PurchaseOrder(
        tenant_id=tenant_id,
        po_number=payload.po_number, vendor_id=payload.vendor_id, warehouse_id=payload.warehouse_id,
        order_date=payload.order_date, expected_date=payload.expected_date, lines=lines,
    )
    return _po_service(db, tenant_id).create(po)


@router.get(
    "/purchase-orders", response_model=Page[PurchaseOrderOut],
    summary="List purchase orders",
    description="Paginated, filterable purchase order listing. Filter by status and/or vendor.",
)
def list_purchase_orders(
    status: Optional[str] = None,
    vendor_id: Optional[uuid.UUID] = None,
    page: PageParams = Depends(),
    db: Session = Depends(get_db),
    tenant_id: uuid.UUID = Depends(get_current_tenant_id),
):
    query = PurchaseOrderRepository(db, tenant_id).filtered_query(status=status, vendor_id=vendor_id)
    return paginate(query, page, PurchaseOrderOut)


@router.get("/purchase-orders/{po_id}", response_model=PurchaseOrderOut)
def get_purchase_order(po_id: uuid.UUID, db: Session = Depends(get_db),
                        tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    return _po_service(db, tenant_id).get_or_404(po_id)


@router.post("/purchase-orders/{po_id}/receive", response_model=PurchaseOrderOut,
             dependencies=[Depends(require_permission("purchase_order:receive"))])
def receive_purchase_order(po_id: uuid.UUID, db: Session = Depends(get_db),
                            tenant_id: uuid.UUID = Depends(get_current_tenant_id),
                            current_user: User = Depends(get_current_user)):
    po = _po_service(db, tenant_id).receive(po_id)
    AuditService(AuditLogRepository(db, tenant_id)).log(
        tenant_id, current_user.id, "purchase_order.receive", "PurchaseOrder", po.id,
        details=f"Received {po.po_number}",
    )
    return po


@router.post("/purchase-orders/{po_id}/cancel", response_model=PurchaseOrderOut,
             dependencies=[Depends(require_permission("purchase_order:cancel"))])
def cancel_purchase_order(po_id: uuid.UUID, db: Session = Depends(get_db),
                           tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    return _po_service(db, tenant_id).cancel(po_id)
