import uuid

from fastapi import HTTPException, status

from app.services.base import BaseService
from app.services.inventory import InventoryService
from app.repositories.procurement import VendorRepository, PurchaseOrderRepository
from app.models.procurement import Vendor, PurchaseOrder, PurchaseOrderLine, PurchaseOrderStatus


class VendorService(BaseService[Vendor]):
    def __init__(self, repository: VendorRepository):
        super().__init__(repository)


class PurchaseOrderService(BaseService[PurchaseOrder]):
    def __init__(self, repository: PurchaseOrderRepository, inventory_service: InventoryService):
        super().__init__(repository)
        self.repository: PurchaseOrderRepository = repository
        self.inventory_service = inventory_service

    def before_create(self, obj: PurchaseOrder) -> None:
        if self.repository.get_by_number(obj.po_number):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"PO number '{obj.po_number}' already exists")
        if not obj.lines:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Purchase order must have at least one line")

    def receive(self, po_id: uuid.UUID) -> PurchaseOrder:
        po = self.get_or_404(po_id)
        if po.status == PurchaseOrderStatus.RECEIVED:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Purchase order already received")
        if po.status == PurchaseOrderStatus.CANCELLED:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Cannot receive a cancelled purchase order")

        for line in po.lines:
            self.inventory_service.receive_stock(
                tenant_id=po.tenant_id,
                product_id=line.product_id,
                warehouse_id=po.warehouse_id,
                quantity=line.quantity,
                reference=po.po_number,
            )

        po.status = PurchaseOrderStatus.RECEIVED
        return self.repository.update(po)

    def cancel(self, po_id: uuid.UUID) -> PurchaseOrder:
        po = self.get_or_404(po_id)
        if po.status == PurchaseOrderStatus.RECEIVED:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Cannot cancel a received purchase order")
        po.status = PurchaseOrderStatus.CANCELLED
        return self.repository.update(po)
