import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, UploadFile, File, Form
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.api.deps import get_current_tenant_id, get_current_user, require_permission
from app.models.identity import User
from app.repositories.platform import FileAssetRepository
from app.services.storage import StorageService
from app.schemas.platform import FileAssetOut

router = APIRouter(prefix="/files", tags=["Files"])


def _service(db: Session, tenant_id: uuid.UUID) -> StorageService:
    return StorageService(FileAssetRepository(db, tenant_id))


@router.post("/upload", response_model=FileAssetOut, status_code=201,
             dependencies=[Depends(require_permission("file:upload"))])
async def upload_file(file: UploadFile = File(...), entity_type: Optional[str] = Form(None),
                       entity_id: Optional[uuid.UUID] = Form(None), db: Session = Depends(get_db),
                       tenant_id: uuid.UUID = Depends(get_current_tenant_id),
                       current_user: User = Depends(get_current_user)):
    content = await file.read()
    return _service(db, tenant_id).save(
        tenant_id=tenant_id, uploaded_by_user_id=current_user.id, filename=file.filename,
        content_type=file.content_type or "application/octet-stream", content=content,
        entity_type=entity_type, entity_id=entity_id,
    )


@router.get("/{file_id}/download")
def download_file(file_id: uuid.UUID, db: Session = Depends(get_db),
                   tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    content, asset = _service(db, tenant_id).read_bytes(file_id)
    return Response(
        content=content, media_type=asset.content_type,
        headers={"Content-Disposition": f'attachment; filename="{asset.filename}"'},
    )


@router.get("/entity/{entity_type}/{entity_id}", response_model=List[FileAssetOut])
def list_files_for_entity(entity_type: str, entity_id: uuid.UUID, db: Session = Depends(get_db),
                           tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    return FileAssetRepository(db, tenant_id).list_for_entity(entity_type, entity_id)


@router.delete("/{file_id}", status_code=204, dependencies=[Depends(require_permission("file:delete"))])
def delete_file(file_id: uuid.UUID, db: Session = Depends(get_db),
                 tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    _service(db, tenant_id).delete(file_id)
