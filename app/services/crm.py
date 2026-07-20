import uuid

from fastapi import HTTPException, status

from app.services.base import BaseService
from app.repositories.crm import CustomerRepository, LeadRepository, OpportunityRepository
from app.models.crm import Customer, Lead, Opportunity, LeadStatus


class CustomerService(BaseService[Customer]):
    def __init__(self, repository: CustomerRepository):
        super().__init__(repository)
        self.repository: CustomerRepository = repository


class LeadService(BaseService[Lead]):
    def __init__(self, repository: LeadRepository, customer_repository: CustomerRepository):
        super().__init__(repository)
        self.repository: LeadRepository = repository
        self.customer_repository = customer_repository

    def convert_to_customer(self, lead_id: uuid.UUID) -> Customer:
        lead = self.get_or_404(lead_id)
        if lead.status == LeadStatus.CONVERTED:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Lead already converted")

        customer = Customer(
            tenant_id=lead.tenant_id,
            name=lead.company_name or lead.full_name,
            email=lead.email,
            phone=lead.phone,
            account_owner_id=lead.owner_id,
        )
        customer = self.customer_repository.create(customer)

        lead.status = LeadStatus.CONVERTED
        lead.converted_customer_id = customer.id
        self.repository.update(lead)

        return customer


class OpportunityService(BaseService[Opportunity]):
    def __init__(self, repository: OpportunityRepository, customer_repository: CustomerRepository):
        super().__init__(repository)
        self.repository: OpportunityRepository = repository
        self.customer_repository = customer_repository

    def before_create(self, obj: Opportunity) -> None:
        customer = self.customer_repository.get(obj.customer_id)
        if not customer:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Customer not found")
