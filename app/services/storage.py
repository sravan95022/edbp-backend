import os
import uuid
from pathlib import Path
from typing import Optional

from fastapi import HTTPException, status

from app.core.config import settings
from app.repositories.platform import FileAssetRepository
from app.models.platform import FileAsset


class StorageService:
    """
    Local-disk backend behind a provider-agnostic interface: save() takes
    raw bytes and returns a storage_path; get_path() resolves a FileAsset
    back to a readable location. Swapping to S3/GCS means changing save()
    to upload and get_path()/download to generate a signed URL — callers
    (routes) don't change.
    """

    def __init__(self, repository: FileAssetRepository):
        self.repository = repository

    def _tenant_dir(self, tenant_id: uuid.UUID) -> Path:
        d = Path(settings.STORAGE_ROOT) / str(tenant_id)
        d.mkdir(parents=True, exist_ok=True)
        return d

    def save(self, tenant_id: uuid.UUID, uploaded_by_user_id: uuid.UUID, filename: str,
              content_type: str, content: bytes, entity_type: Optional[str] = None,
              entity_id: Optional[uuid.UUID] = None) -> FileAsset:
        if not content:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Empty file")

        file_id = uuid.uuid4()
        safe_name = filename.replace("/", "_").replace("\\", "_")
        disk_filename = f"{file_id}_{safe_name}"
        dest = self._tenant_dir(tenant_id) / disk_filename
        dest.write_bytes(content)

        asset = FileAsset(
            id=file_id, tenant_id=tenant_id, uploaded_by_user_id=uploaded_by_user_id,
            filename=filename, content_type=content_type, size_bytes=len(content),
            storage_path=str(dest), entity_type=entity_type, entity_id=entity_id,
        )
        return self.repository.create(asset)

    def get_or_404(self, file_id: uuid.UUID) -> FileAsset:
        asset = self.repository.get(file_id)
        if not asset:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")
        return asset

    def read_bytes(self, file_id: uuid.UUID) -> tuple[bytes, FileAsset]:
        asset = self.get_or_404(file_id)
        path = Path(asset.storage_path)
        if not path.exists():
            raise HTTPException(status_code=status.HTTP_410_GONE, detail="File content missing from storage")
        return path.read_bytes(), asset

    def delete(self, file_id: uuid.UUID) -> None:
        asset = self.get_or_404(file_id)
        path = Path(asset.storage_path)
        if path.exists():
            os.remove(path)
        self.repository.delete(asset)
