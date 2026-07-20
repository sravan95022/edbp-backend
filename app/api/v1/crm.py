import uuid
from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.api.deps import get_current_tenant_id, require_permission
from app.repositories.crm import CustomerRepository, LeadRepository, OpportunityRepository
from app.services.crm import CustomerService, LeadService, OpportunityService
from app.models.crm import Customer, Lead, Opportunity
from app.schemas.crm import (
    CustomerCreate, CustomerUpdate, CustomerOut,
    LeadCreate, LeadUpdate, LeadOut,
    OpportunityCreate, OpportunityUpdate, OpportunityOut,
)

router = APIRouter(prefix="/crm", tags=["CRM"])


def _customer_repo(db, tenant_id):
    return CustomerRepository(db, tenant_id)


def _customer_service(db: Session, tenant_id: uuid.UUID) -> CustomerService:
    return CustomerService(_customer_repo(db, tenant_id))


def _lead_service(db: Session, tenant_id: uuid.UUID) -> LeadService:
    return LeadService(LeadRepository(db, tenant_id), _customer_repo(db, tenant_id))


def _opportunity_service(db: Session, tenant_id: uuid.UUID) -> OpportunityService:
    return OpportunityService(OpportunityRepository(db, tenant_id), _customer_repo(db, tenant_id))


# --- Customers ---

@router.post("/customers", response_model=CustomerOut, status_code=201,
             dependencies=[Depends(require_permission("customer:create"))])
def create_customer(payload: CustomerCreate, db: Session = Depends(get_db),
                     tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    customer = Customer(tenant_id=tenant_id, **payload.model_dump())
    return _customer_service(db, tenant_id).create(customer)


@router.get("/customers", response_model=List[CustomerOut])
def list_customers(skip: int = 0, limit: int = 100, db: Session = Depends(get_db),
                    tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    return _customer_service(db, tenant_id).list(skip=skip, limit=limit)


@router.get("/customers/{customer_id}", response_model=CustomerOut)
def get_customer(customer_id: uuid.UUID, db: Session = Depends(get_db),
                  tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    return _customer_service(db, tenant_id).get_or_404(customer_id)


@router.patch("/customers/{customer_id}", response_model=CustomerOut,
              dependencies=[Depends(require_permission("customer:update"))])
def update_customer(customer_id: uuid.UUID, payload: CustomerUpdate, db: Session = Depends(get_db),
                     tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    updates = payload.model_dump(exclude_unset=True)
    return _customer_service(db, tenant_id).update(customer_id, updates)


# --- Leads ---

@router.post("/leads", response_model=LeadOut, status_code=201,
             dependencies=[Depends(require_permission("lead:create"))])
def create_lead(payload: LeadCreate, db: Session = Depends(get_db),
                 tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    lead = Lead(tenant_id=tenant_id, **payload.model_dump())
    return _lead_service(db, tenant_id).create(lead)


@router.get("/leads", response_model=List[LeadOut])
def list_leads(skip: int = 0, limit: int = 100, db: Session = Depends(get_db),
               tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    return _lead_service(db, tenant_id).list(skip=skip, limit=limit)


@router.patch("/leads/{lead_id}", response_model=LeadOut,
              dependencies=[Depends(require_permission("lead:update"))])
def update_lead(lead_id: uuid.UUID, payload: LeadUpdate, db: Session = Depends(get_db),
                 tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    updates = payload.model_dump(exclude_unset=True)
    return _lead_service(db, tenant_id).update(lead_id, updates)


@router.post("/leads/{lead_id}/convert", response_model=CustomerOut,
             dependencies=[Depends(require_permission("lead:convert"))])
def convert_lead(lead_id: uuid.UUID, db: Session = Depends(get_db),
                  tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    return _lead_service(db, tenant_id).convert_to_customer(lead_id)


# --- Opportunities ---

@router.post("/opportunities", response_model=OpportunityOut, status_code=201,
             dependencies=[Depends(require_permission("opportunity:create"))])
def create_opportunity(payload: OpportunityCreate, db: Session = Depends(get_db),
                        tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    opp = Opportunity(tenant_id=tenant_id, **payload.model_dump())
    return _opportunity_service(db, tenant_id).create(opp)


@router.get("/customers/{customer_id}/opportunities", response_model=List[OpportunityOut])
def list_customer_opportunities(customer_id: uuid.UUID, db: Session = Depends(get_db),
                                 tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    return OpportunityRepository(db, tenant_id).list_by_customer(customer_id)


@router.patch("/opportunities/{opportunity_id}", response_model=OpportunityOut,
              dependencies=[Depends(require_permission("opportunity:update"))])
def update_opportunity(opportunity_id: uuid.UUID, payload: OpportunityUpdate, db: Session = Depends(get_db),
                        tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    updates = payload.model_dump(exclude_unset=True)
    return _opportunity_service(db, tenant_id).update(opportunity_id, updates)
