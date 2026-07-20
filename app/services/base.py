"""
Generic service layer — business logic and validation live here, never in
routers or repositories. Module services (EmployeeService, InvoiceService,
...) subclass BaseService and override hooks like before_create for
module-specific rules (e.g. "employee code must be unique").
"""
import uuid
from typing import Generic, TypeVar, Type, Optional, List

from fastapi import HTTPException, status

from app.repositories.base import TenantRepository

ModelType = TypeVar("ModelType")


class BaseService(Generic[ModelType]):
    def __init__(self, repository: TenantRepository):
        self.repository = repository

    def get_or_404(self, id: uuid.UUID) -> ModelType:
        obj = self.repository.get(id)
        if not obj:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resource not found")
        return obj

    def list(self, skip: int = 0, limit: int = 100) -> List[ModelType]:
        return self.repository.list(skip=skip, limit=limit)

    def create(self, obj: ModelType) -> ModelType:
        self.before_create(obj)
        created = self.repository.create(obj)
        self.after_create(created)
        return created

    def update(self, id: uuid.UUID, updates: dict) -> ModelType:
        obj = self.get_or_404(id)
        for field, value in updates.items():
            setattr(obj, field, value)
        self.before_update(obj)
        return self.repository.update(obj)

    def delete(self, id: uuid.UUID) -> None:
        obj = self.get_or_404(id)
        self.repository.soft_delete(obj)

    # --- Override points for module-specific business rules ---
    def before_create(self, obj: ModelType) -> None:
        pass

    def after_create(self, obj: ModelType) -> None:
        pass

    def before_update(self, obj: ModelType) -> None:
        pass
