import uuid
from typing import Optional, List

from sqlalchemy.orm import Session

from app.repositories.base import TenantRepository
from app.models.accounting import Account, JournalEntry, JournalEntryLine


class AccountRepository(TenantRepository[Account]):
    def __init__(self, db: Session, tenant_id: uuid.UUID):
        super().__init__(Account, db, tenant_id)

    def get_by_code(self, code: str) -> Optional[Account]:
        return (
            self.db.query(Account)
            .filter(Account.tenant_id == self.tenant_id, Account.code == code)
            .first()
        )


class JournalEntryRepository(TenantRepository[JournalEntry]):
    def __init__(self, db: Session, tenant_id: uuid.UUID):
        super().__init__(JournalEntry, db, tenant_id)

    def get_by_number(self, entry_number: str) -> Optional[JournalEntry]:
        return (
            self.db.query(JournalEntry)
            .filter(JournalEntry.tenant_id == self.tenant_id, JournalEntry.entry_number == entry_number)
            .first()
        )

    def filtered_query(self, status: Optional[str] = None):
        q = self.query()
        if status is not None:
            q = q.filter(JournalEntry.status == status)
        return q.order_by(JournalEntry.entry_date.desc())

    def list_lines_for_account(self, account_id: uuid.UUID) -> List[JournalEntryLine]:
        """Only lines belonging to POSTED entries count toward a real balance."""
        return (
            self.db.query(JournalEntryLine)
            .join(JournalEntry, JournalEntryLine.journal_entry_id == JournalEntry.id)
            .filter(
                JournalEntryLine.tenant_id == self.tenant_id,
                JournalEntryLine.account_id == account_id,
                JournalEntry.status == "posted",
            )
            .all()
        )
