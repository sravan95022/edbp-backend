from fastapi import HTTPException, status

from app.services.base import BaseService
from app.repositories.employee import EmployeeRepository
from app.models.employee import Employee


class EmployeeService(BaseService[Employee]):
    def __init__(self, repository: EmployeeRepository):
        super().__init__(repository)
        self.repository: EmployeeRepository = repository

    def before_create(self, obj: Employee) -> None:
        if self.repository.get_by_code(obj.employee_code):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Employee code '{obj.employee_code}' already exists",
            )
        if obj.manager_id:
            manager = self.repository.get(obj.manager_id)
            if not manager:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Manager not found")

    def before_update(self, obj: Employee) -> None:
        # Prevent an employee from being their own manager (direct or via update)
        if obj.manager_id and obj.manager_id == obj.id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Employee cannot manage themself")
