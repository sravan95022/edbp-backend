import uuid
from decimal import Decimal
from typing import Optional
from pydantic import BaseModel, EmailStr

from app.models.crm import CustomerType, LeadStatus, OpportunityStage


class CustomerCreate(BaseModel):
    name: str
    type: CustomerType = CustomerType.BUSINESS
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    billing_address: Optional[str] = None
    account_owner_id: Optional[uuid.UUID] = None


class CustomerUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    billing_address: Optional[str] = None
    account_owner_id: Optional[uuid.UUID] = None


class CustomerOut(BaseModel):
    id: uuid.UUID
    name: str
    type: CustomerType
    email: Optional[EmailStr]
    phone: Optional[str]
    billing_address: Optional[str]
    account_owner_id: Optional[uuid.UUID]
    is_active: bool

    class Config:
        from_attributes = True


class LeadCreate(BaseModel):
    full_name: str
    company_name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    source: Optional[str] = None
    owner_id: Optional[uuid.UUID] = None


class LeadUpdate(BaseModel):
    status: Optional[LeadStatus] = None
    owner_id: Optional[uuid.UUID] = None


class LeadOut(BaseModel):
    id: uuid.UUID
    full_name: str
    company_name: Optional[str]
    email: Optional[EmailStr]
    phone: Optional[str]
    source: Optional[str]
    status: LeadStatus
    owner_id: Optional[uuid.UUID]
    converted_customer_id: Optional[uuid.UUID]
    is_active: bool

    class Config:
        from_attributes = True


class OpportunityCreate(BaseModel):
    customer_id: uuid.UUID
    owner_id: Optional[uuid.UUID] = None
    title: str
    stage: OpportunityStage = OpportunityStage.PROSPECTING
    amount: Optional[Decimal] = None
    notes: Optional[str] = None


class OpportunityUpdate(BaseModel):
    stage: Optional[OpportunityStage] = None
    amount: Optional[Decimal] = None
    notes: Optional[str] = None


class OpportunityOut(BaseModel):
    id: uuid.UUID
    customer_id: uuid.UUID
    owner_id: Optional[uuid.UUID]
    title: str
    stage: OpportunityStage
    amount: Optional[Decimal]
    notes: Optional[str]
    is_active: bool

    class Config:
        from_attributes = True
