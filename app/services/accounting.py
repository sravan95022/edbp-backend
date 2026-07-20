import uuid
from decimal import Decimal

from fastapi import HTTPException, status

from app.services.base import BaseService
from app.repositories.accounting import AccountRepository, JournalEntryRepository
from app.models.accounting import Account, JournalEntry, JournalEntryStatus
from app.schemas.accounting import AccountBalanceOut


class AccountService(BaseService[Account]):
    def __init__(self, repository: AccountRepository):
        super().__init__(repository)
        self.repository: AccountRepository = repository

    def before_create(self, obj: Account) -> None:
        if self.repository.get_by_code(obj.code):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Account code '{obj.code}' already exists")


class JournalEntryService(BaseService[JournalEntry]):
    def __init__(self, repository: JournalEntryRepository):
        super().__init__(repository)
        self.repository: JournalEntryRepository = repository

    def before_create(self, obj: JournalEntry) -> None:
        if self.repository.get_by_number(obj.entry_number):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Entry number '{obj.entry_number}' already exists")
        if not obj.lines:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Journal entry must have at least one line")

    def post(self, entry_id: uuid.UUID) -> JournalEntry:
        """
        Posts a draft entry. This is the ONE place double-entry balance is
        enforced — a draft may be temporarily unbalanced while being built,
        but nothing can be posted (become authoritative) unless
        sum(debit) == sum(credit).
        """
        entry = self.get_or_404(entry_id)
        if entry.status != JournalEntryStatus.DRAFT:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Cannot post entry in status '{entry.status}'")

        total_debit = sum((line.debit for line in entry.lines), Decimal("0"))
        total_credit = sum((line.credit for line in entry.lines), Decimal("0"))
        if total_debit != total_credit:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Entry does not balance: debit={total_debit}, credit={total_credit}",
            )
        if total_debit == 0:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Entry has zero value")

        entry.status = JournalEntryStatus.POSTED
        return self.repository.update(entry)

    def void(self, entry_id: uuid.UUID) -> JournalEntry:
        entry = self.get_or_404(entry_id)
        if entry.status != JournalEntryStatus.POSTED:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Only posted entries can be voided")
        entry.status = JournalEntryStatus.VOID
        return self.repository.update(entry)

    def get_account_balance(self, account_id: uuid.UUID) -> AccountBalanceOut:
        lines = self.repository.list_lines_for_account(account_id)
        total_debit = sum((l.debit for l in lines), Decimal("0"))
        total_credit = sum((l.credit for l in lines), Decimal("0"))
        return AccountBalanceOut(
            account_id=account_id, total_debit=total_debit, total_credit=total_credit,
            balance=total_debit - total_credit,
        )
