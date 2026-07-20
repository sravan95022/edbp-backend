"""
Customer / CRM module.

Customer: converted, billable account.
Lead: unqualified prospect, may convert into a Customer.
Opportunity: a deal in progress against a Customer (pipeline tracking).
"""
import enum

from sqlalchemy import Column, String, ForeignKey, Enum, Numeric, Text
from sqlalchemy.dialects.postgresql import UUID

from app.core.database import TenantBaseModel


class CustomerType(str, enum.Enum):
    INDIVIDUAL = "individual"
    BUSINESS = "business"


class LeadStatus(str, enum.Enum):
    NEW = "new"
    CONTACTED = "contacted"
    QUALIFIED = "qualified"
    DISQUALIFIED = "disqualified"
    CONVERTED = "converted"


class OpportunityStage(str, enum.Enum):
    PROSPECTING = "prospecting"
    PROPOSAL = "proposal"
    NEGOTIATION = "negotiation"
    WON = "won"
    LOST = "lost"


class Customer(TenantBaseModel):
    __tablename__ = "customers"

    name = Column(String(255), nullable=False)
    type = Column(Enum(CustomerType), default=CustomerType.BUSINESS, nullable=False)
    email = Column(String(255), nullable=True)
    phone = Column(String(30), nullable=True)
    billing_address = Column(Text, nullable=True)
    account_owner_id = Column(UUID(as_uuid=True), ForeignKey("employees.id"), nullable=True)


class Lead(TenantBaseModel):
    __tablename__ = "leads"

    full_name = Column(String(255), nullable=False)
    company_name = Column(String(255), nullable=True)
    email = Column(String(255), nullable=True)
    phone = Column(String(30), nullable=True)
    source = Column(String(100), nullable=True)  # "website", "referral", "cold_call"...
    status = Column(Enum(LeadStatus), default=LeadStatus.NEW, nullable=False)
    owner_id = Column(UUID(as_uuid=True), ForeignKey("employees.id"), nullable=True)
    converted_customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id"), nullable=True)


class Opportunity(TenantBaseModel):
    __tablename__ = "opportunities"

    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id"), nullable=False, index=True)
    owner_id = Column(UUID(as_uuid=True), ForeignKey("employees.id"), nullable=True)
    title = Column(String(255), nullable=False)
    stage = Column(Enum(OpportunityStage), default=OpportunityStage.PROSPECTING, nullable=False)
    amount = Column(Numeric(14, 2), nullable=True)
    notes = Column(Text, nullable=True)
