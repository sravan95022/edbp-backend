import uuid
from datetime import date
from typing import Optional
from pydantic import BaseModel, EmailStr

from app.models.employee import EmploymentStatus


class EmployeeCreate(BaseModel):
    organization_id: uuid.UUID
    department_id: Optional[uuid.UUID] = None
    manager_id: Optional[uuid.UUID] = None
    user_id: Optional[uuid.UUID] = None
    employee_code: str
    full_name: str
    email: EmailStr
    phone: Optional[str] = None
    designation: Optional[str] = None
    date_of_joining: date


class EmployeeUpdate(BaseModel):
    department_id: Optional[uuid.UUID] = None
    manager_id: Optional[uuid.UUID] = None
    designation: Optional[str] = None
    phone: Optional[str] = None
    status: Optional[EmploymentStatus] = None


class EmployeeOut(BaseModel):
    id: uuid.UUID
    organization_id: uuid.UUID
    department_id: Optional[uuid.UUID]
    manager_id: Optional[uuid.UUID]
    employee_code: str
    full_name: str
    email: EmailStr
    phone: Optional[str]
    designation: Optional[str]
    date_of_joining: date
    status: EmploymentStatus
    is_active: bool

    class Config:
        from_attributes = True
