import uuid
from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.api.deps import get_current_tenant_id, require_permission
from app.repositories.organization import OrganizationRepository, DepartmentRepository
from app.services.organization import OrganizationService, DepartmentService
from app.models.organization import Organization, Department
from app.schemas.organization import (
    OrganizationCreate, OrganizationUpdate, OrganizationOut,
    DepartmentCreate, DepartmentUpdate, DepartmentOut,
)

router = APIRouter(prefix="/organizations", tags=["Organization"])


def _org_service(db: Session, tenant_id: uuid.UUID) -> OrganizationService:
    return OrganizationService(OrganizationRepository(db, tenant_id))


def _dept_service(db: Session, tenant_id: uuid.UUID) -> DepartmentService:
    return DepartmentService(DepartmentRepository(db, tenant_id))


@router.post("", response_model=OrganizationOut, status_code=201,
             dependencies=[Depends(require_permission("organization:create"))])
def create_organization(payload: OrganizationCreate, db: Session = Depends(get_db),
                         tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    org = Organization(tenant_id=tenant_id, **payload.model_dump())
    return _org_service(db, tenant_id).create(org)


@router.get("", response_model=List[OrganizationOut])
def list_organizations(skip: int = 0, limit: int = 100, db: Session = Depends(get_db),
                        tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    return _org_service(db, tenant_id).list(skip=skip, limit=limit)


@router.get("/{organization_id}", response_model=OrganizationOut)
def get_organization(organization_id: uuid.UUID, db: Session = Depends(get_db),
                      tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    return _org_service(db, tenant_id).get_or_404(organization_id)


@router.patch("/{organization_id}", response_model=OrganizationOut,
              dependencies=[Depends(require_permission("organization:update"))])
def update_organization(organization_id: uuid.UUID, payload: OrganizationUpdate, db: Session = Depends(get_db),
                         tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    updates = payload.model_dump(exclude_unset=True)
    return _org_service(db, tenant_id).update(organization_id, updates)


@router.delete("/{organization_id}", status_code=204,
               dependencies=[Depends(require_permission("organization:delete"))])
def delete_organization(organization_id: uuid.UUID, db: Session = Depends(get_db),
                         tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    _org_service(db, tenant_id).delete(organization_id)


# --- Departments (nested under organizations) ---

@router.post("/{organization_id}/departments", response_model=DepartmentOut, status_code=201,
             dependencies=[Depends(require_permission("department:create"))])
def create_department(organization_id: uuid.UUID, payload: DepartmentCreate, db: Session = Depends(get_db),
                       tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    dept = Department(tenant_id=tenant_id, **{**payload.model_dump(), "organization_id": organization_id})
    return _dept_service(db, tenant_id).create(dept)


@router.get("/{organization_id}/departments", response_model=List[DepartmentOut])
def list_departments(organization_id: uuid.UUID, db: Session = Depends(get_db),
                      tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    return DepartmentRepository(db, tenant_id).list_by_organization(organization_id)


@router.patch("/departments/{department_id}", response_model=DepartmentOut,
              dependencies=[Depends(require_permission("department:update"))])
def update_department(department_id: uuid.UUID, payload: DepartmentUpdate, db: Session = Depends(get_db),
                       tenant_id: uuid.UUID = Depends(get_current_tenant_id)):
    updates = payload.model_dump(exclude_unset=True)
    return _dept_service(db, tenant_id).update(department_id, updates)
