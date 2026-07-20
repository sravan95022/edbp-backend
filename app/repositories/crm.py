import uuid
from typing import List

from sqlalchemy.orm import Session

from app.repositories.base import TenantRepository
from app.models.crm import Customer, Lead, Opportunity


class CustomerRepository(TenantRepository[Customer]):
    def __init__(self, db: Session, tenant_id: uuid.UUID):
        super().__init__(Customer, db, tenant_id)


class LeadRepository(TenantRepository[Lead]):
    def __init__(self, db: Session, tenant_id: uuid.UUID):
        super().__init__(Lead, db, tenant_id)

    def list_by_status(self, status: str) -> List[Lead]:
        return (
            self.db.query(Lead)
            .filter(Lead.tenant_id == self.tenant_id, Lead.status == status)
            .all()
        )


class OpportunityRepository(TenantRepository[Opportunity]):
    def __init__(self, db: Session, tenant_id: uuid.UUID):
        super().__init__(Opportunity, db, tenant_id)

    def list_by_customer(self, customer_id: uuid.UUID) -> List[Opportunity]:
        return (
            self.db.query(Opportunity)
            .filter(Opportunity.tenant_id == self.tenant_id, Opportunity.customer_id == customer_id)
            .all()
        )
