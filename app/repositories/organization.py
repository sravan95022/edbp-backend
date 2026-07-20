import uuid
from typing import Optional, List

from sqlalchemy.orm import Session

from app.repositories.base import TenantRepository
from app.models.organization import Organization, Department


class OrganizationRepository(TenantRepository[Organization]):
    def __init__(self, db: Session, tenant_id: uuid.UUID):
        super().__init__(Organization, db, tenant_id)

    def get_by_code(self, code: str) -> Optional[Organization]:
        return (
            self.db.query(Organization)
            .filter(Organization.tenant_id == self.tenant_id, Organization.code == code)
            .first()
        )


class DepartmentRepository(TenantRepository[Department]):
    def __init__(self, db: Session, tenant_id: uuid.UUID):
        super().__init__(Department, db, tenant_id)

    def list_by_organization(self, organization_id: uuid.UUID) -> List[Department]:
        return (
            self.db.query(Department)
            .filter(Department.tenant_id == self.tenant_id, Department.organization_id == organization_id)
            .all()
        )
