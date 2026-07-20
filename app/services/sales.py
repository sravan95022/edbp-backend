import uuid

from fastapi import HTTPException, status

from app.services.base import BaseService
from app.services.inventory import InventoryService
from app.repositories.sales import SalesOrderRepository
from app.models.sales import SalesOrder, SalesOrderStatus


class SalesOrderService(BaseService[SalesOrder]):
    def __init__(self, repository: SalesOrderRepository, inventory_service: InventoryService):
        super().__init__(repository)
        self.repository: SalesOrderRepository = repository
        self.inventory_service = inventory_service

    def before_create(self, obj: SalesOrder) -> None:
        if self.repository.get_by_number(obj.so_number):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"SO number '{obj.so_number}' already exists")
        if not obj.lines:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Sales order must have at least one line")

    def confirm(self, so_id: uuid.UUID) -> SalesOrder:
        """
        Confirms the order and issues stock for every line. All-or-nothing:
        if any line has insufficient stock, InventoryService raises before
        any movement for this order is committed further, and the whole
        request rolls back (FastAPI's session lifecycle handles the abort).
        """
        so = self.get_or_404(so_id)
        if so.status != SalesOrderStatus.DRAFT:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Cannot confirm order in status '{so.status}'")

        for line in so.lines:
            self.inventory_service.issue_stock(
                tenant_id=so.tenant_id,
                product_id=line.product_id,
                warehouse_id=so.warehouse_id,
                quantity=line.quantity,
                reference=so.so_number,
            )

        so.status = SalesOrderStatus.CONFIRMED
        return self.repository.update(so)

    def cancel(self, so_id: uuid.UUID) -> SalesOrder:
        so = self.get_or_404(so_id)
        if so.status == SalesOrderStatus.FULFILLED:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Cannot cancel a fulfilled order")
        so.status = SalesOrderStatus.CANCELLED
        return self.repository.update(so)
