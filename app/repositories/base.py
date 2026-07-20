"""
Generic repository layer.

Every module (Employee, Customer, Inventory, ...) gets its repository by
subclassing TenantRepository — this is what lets a 300-table schema stay
manageable instead of hand-writing CRUD 300 times.

TenantRepository ALWAYS filters by tenant_id. This is the single choke
point that prevents cross-tenant data leaks — services should never query
the model directly, only through a repository.
"""
import uuid
from typing import Generic, TypeVar, Type, Optional, List

from sqlalchemy.orm import Session

from app.core.database import Base

ModelType = TypeVar("ModelType", bound=Base)


class BaseRepository(Generic[ModelType]):
    """For platform-global tables (Tenant, Permission) with no tenant_id column."""

    def __init__(self, model: Type[ModelType], db: Session):
        self.model = model
        self.db = db

    def get(self, id: uuid.UUID) -> Optional[ModelType]:
        return self.db.query(self.model).filter(self.model.id == id).first()

    def list(self, skip: int = 0, limit: int = 100) -> List[ModelType]:
        return self.db.query(self.model).offset(skip).limit(limit).all()

    def create(self, obj: ModelType) -> ModelType:
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def update(self, obj: ModelType) -> ModelType:
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def delete(self, obj: ModelType) -> None:
        self.db.delete(obj)
        self.db.commit()

    def soft_delete(self, obj: ModelType) -> ModelType:
        obj.is_active = False
        return self.update(obj)


class TenantRepository(BaseRepository[ModelType]):
    """
    For every tenant-scoped table. Wraps every read in a tenant_id filter.
    Module repositories (e.g. EmployeeRepository) subclass this and only
    add module-specific query methods — get/list/create/update/delete are
    inherited for free.
    """

    def __init__(self, model: Type[ModelType], db: Session, tenant_id: uuid.UUID):
        super().__init__(model, db)
        self.tenant_id = tenant_id

    def get(self, id: uuid.UUID) -> Optional[ModelType]:
        return (
            self.db.query(self.model)
            .filter(self.model.id == id, self.model.tenant_id == self.tenant_id)
            .first()
        )

    def list(self, skip: int = 0, limit: int = 100) -> List[ModelType]:
        return (
            self.db.query(self.model)
            .filter(self.model.tenant_id == self.tenant_id)
            .offset(skip)
            .limit(limit)
            .all()
        )

    def count(self) -> int:
        return self.db.query(self.model).filter(self.model.tenant_id == self.tenant_id).count()

    def query(self):
        """Returns the base tenant-scoped SQLAlchemy Query, for callers that need
        to compose additional filters before paginating (see core/pagination.py)."""
        return self.db.query(self.model).filter(self.model.tenant_id == self.tenant_id)
