"""
Accounting module — double-entry bookkeeping core.

Account = chart of accounts node (self-referencing for hierarchy, e.g.
"Current Assets" -> "Cash", "Bank").
JournalEntry = one accounting transaction; only becomes authoritative once
posted (status DRAFT -> POSTED). A posted entry's lines must balance:
sum(debit) == sum(credit) — enforced in AccountingService before posting,
never at the DB layer, since drafts are allowed to be temporarily unbalanced
while being edited.
"""
import enum

from sqlalchemy import Column, String, ForeignKey, Numeric, Enum, Date, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import TenantBaseModel


class AccountType(str, enum.Enum):
    ASSET = "asset"
    LIABILITY = "liability"
    EQUITY = "equity"
    REVENUE = "revenue"
    EXPENSE = "expense"


class JournalEntryStatus(str, enum.Enum):
    DRAFT = "draft"
    POSTED = "posted"
    VOID = "void"


class Account(TenantBaseModel):
    __tablename__ = "accounts"

    code = Column(String(20), nullable=False, index=True)  # e.g. "1000", "4000"
    name = Column(String(255), nullable=False)
    type = Column(Enum(AccountType), nullable=False)
    parent_account_id = Column(UUID(as_uuid=True), ForeignKey("accounts.id"), nullable=True)

    parent = relationship("Account", remote_side="Account.id", backref="children")


class JournalEntry(TenantBaseModel):
    __tablename__ = "journal_entries"

    entry_number = Column(String(50), nullable=False, index=True)
    entry_date = Column(Date, nullable=False)
    description = Column(Text, nullable=True)
    status = Column(Enum(JournalEntryStatus), default=JournalEntryStatus.DRAFT, nullable=False)
    reference = Column(String(150), nullable=True)  # e.g. "INV-0001", "PAYROLL-2026-06"

    lines = relationship("JournalEntryLine", back_populates="journal_entry", cascade="all, delete-orphan")


class JournalEntryLine(TenantBaseModel):
    __tablename__ = "journal_entry_lines"

    journal_entry_id = Column(UUID(as_uuid=True), ForeignKey("journal_entries.id"), nullable=False, index=True)
    account_id = Column(UUID(as_uuid=True), ForeignKey("accounts.id"), nullable=False, index=True)
    debit = Column(Numeric(14, 2), nullable=False, default=0)
    credit = Column(Numeric(14, 2), nullable=False, default=0)
    memo = Column(String(255), nullable=True)

    journal_entry = relationship("JournalEntry", back_populates="lines")
