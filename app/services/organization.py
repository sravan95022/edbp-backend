from fastapi import HTTPException, status

from app.services.base import BaseService
from app.repositories.organization import OrganizationRepository, DepartmentRepository
from app.models.organization import Organization, Department


class OrganizationService(BaseService[Organization]):
    def __init__(self, repository: OrganizationRepository):
        super().__init__(repository)
        self.repository: OrganizationRepository = repository

    def before_create(self, obj: Organization) -> None:
        if self.repository.get_by_code(obj.code):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Organization code '{obj.code}' already exists for this tenant",
            )


class DepartmentService(BaseService[Department]):
    def __init__(self, repository: DepartmentRepository):
        super().__init__(repository)
        self.repository: DepartmentRepository = repository

    def before_create(self, obj: Department) -> None:
        if obj.parent_department_id:
            parent = self.repository.get(obj.parent_department_id)
            if not parent:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Parent department not found")
            if parent.organization_id != obj.organization_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Parent department must belong to the same organization",
                )
