import uuid
from datetime import date
from decimal import Decimal
from typing import Optional, List
from pydantic import BaseModel, Field, model_validator

from app.models.accounting import AccountType, JournalEntryStatus


class AccountCreate(BaseModel):
    code: str
    name: str
    type: AccountType
    parent_account_id: Optional[uuid.UUID] = None


class AccountOut(BaseModel):
    id: uuid.UUID
    code: str
    name: str
    type: AccountType
    parent_account_id: Optional[uuid.UUID]
    is_active: bool

    class Config:
        from_attributes = True


class JournalEntryLineCreate(BaseModel):
    account_id: uuid.UUID
    debit: Decimal = Field(default=Decimal("0"), ge=0)
    credit: Decimal = Field(default=Decimal("0"), ge=0)
    memo: Optional[str] = None

    @model_validator(mode="after")
    def exactly_one_side_set(self):
        if (self.debit > 0) == (self.credit > 0):
            raise ValueError("Exactly one of debit or credit must be greater than zero, not both or neither")
        return self


class JournalEntryLineOut(BaseModel):
    id: uuid.UUID
    account_id: uuid.UUID
    debit: Decimal
    credit: Decimal
    memo: Optional[str]

    class Config:
        from_attributes = True


class JournalEntryCreate(BaseModel):
    entry_number: str = Field(..., min_length=1, max_length=50)
    entry_date: date
    description: Optional[str] = None
    reference: Optional[str] = None
    lines: List[JournalEntryLineCreate] = Field(..., min_length=1, description="At least one line is required")


class JournalEntryOut(BaseModel):
    id: uuid.UUID
    entry_number: str
    entry_date: date
    description: Optional[str]
    reference: Optional[str]
    status: JournalEntryStatus
    lines: List[JournalEntryLineOut]

    class Config:
        from_attributes = True


class AccountBalanceOut(BaseModel):
    account_id: uuid.UUID
    total_debit: Decimal
    total_credit: Decimal
    balance: Decimal
