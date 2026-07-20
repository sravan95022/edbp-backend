import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.pagination import PageParams, Page, paginate
from app.api.deps import get_current_tenant_id, get_current_user, require_permission
from app.models.identity import User
from app.repositories.accounting import AccountRepository, JournalEntryRepository
from app.repositories.platform import AuditLogRepository
from app.services.accounting import AccountService, JournalEntryService
from app.services.audit import AuditService
from app.models.accounting import Account, JournalEntry, JournalEntryLine
from app.schemas.accounting import (
    AccountCreate, AccountOut, JournalEntryCreate, JournalEntryOut, AccountBalanceOut,
)

router = APIRouter(prefix="/accounting", tags=["Accounting"])


def _je_service(db: Session, tenant_id: uuid.UUID) -> JournalEntryService:
    return JournalEntryService(JournalEntryRepository(db, tenant_id))


@router.post("/accounts", response_model=AccountOut, status_code=201,
             dependencies=[Depends(require_permission("account:create"))])
def create_account(payload: AccountCreate, db: Session = Depends(get_db),
                    tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    account = Account(tenant_id=tenant_id, **payload.model_dump())
    return AccountService(AccountRepository(db, tenant_id)).create(account)


@router.get("/accounts", response_model=List[AccountOut])
def list_accounts(db: Session = Depends(get_db), tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    return AccountService(AccountRepository(db, tenant_id)).list(limit=1000)


@router.get("/accounts/{account_id}/balance", response_model=AccountBalanceOut)
def get_account_balance(account_id: uuid.UUID, db: Session = Depends(get_db),
                         tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    return _je_service(db, tenant_id).get_account_balance(account_id)


@router.post("/journal-entries", response_model=JournalEntryOut, status_code=201,
             dependencies=[Depends(require_permission("journal_entry:create"))])
def create_journal_entry(payload: JournalEntryCreate, db: Session = Depends(get_db),
                          tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    lines = [JournalEntryLine(tenant_id=tenant_id, **line.model_dump()) for line in payload.lines]
    entry = JournalEntry(
        tenant_id=tenant_id, entry_number=payload.entry_number, entry_date=payload.entry_date,
        description=payload.description, reference=payload.reference, lines=lines,
    )
    return _je_service(db, tenant_id).create(entry)


@router.get(
    "/journal-entries", response_model=Page[JournalEntryOut],
    summary="List journal entries",
    description="Paginated, filterable journal entry listing. Filter by status (draft/posted/void).",
)
def list_journal_entries(
    status: Optional[str] = None,
    page: PageParams = Depends(),
    db: Session = Depends(get_db),
    tenant_id: uuid.UUID = Depends(get_current_tenant_id),
):
    query = JournalEntryRepository(db, tenant_id).filtered_query(status=status)
    return paginate(query, page, JournalEntryOut)


@router.get("/journal-entries/{entry_id}", response_model=JournalEntryOut)
def get_journal_entry(entry_id: uuid.UUID, db: Session = Depends(get_db),
                       tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    return _je_service(db, tenant_id).get_or_404(entry_id)


@router.post("/journal-entries/{entry_id}/post", response_model=JournalEntryOut,
             dependencies=[Depends(require_permission("journal_entry:post"))])
def post_journal_entry(entry_id: uuid.UUID, db: Session = Depends(get_db),
                        tenant_id: uuid.UUID = Depends(get_current_tenant_id),
                        current_user: User = Depends(get_current_user)):
    entry = _je_service(db, tenant_id).post(entry_id)
    AuditService(AuditLogRepository(db, tenant_id)).log(
        tenant_id, current_user.id, "journal_entry.post", "JournalEntry", entry.id,
        details=f"Posted {entry.entry_number}",
    )
    return entry


@router.post("/journal-entries/{entry_id}/void", response_model=JournalEntryOut,
             dependencies=[Depends(require_permission("journal_entry:void"))])
def void_journal_entry(entry_id: uuid.UUID, db: Session = Depends(get_db),
                        tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    return _je_service(db, tenant_id).void(entry_id)
