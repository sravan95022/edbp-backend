import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.api.deps import get_current_tenant_id
from app.services.search import SearchService
from app.schemas.platform import SearchResponse

router = APIRouter(prefix="/search", tags=["Search"])


@router.get("", response_model=SearchResponse)
def search(q: str, db: Session = Depends(get_db), tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    results = SearchService(db, tenant_id).search(q)
    return SearchResponse(query=q, results=results)
