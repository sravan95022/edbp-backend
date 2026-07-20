import uuid
from typing import Optional
from pydantic import BaseModel


class OrganizationCreate(BaseModel):
    name: str
    legal_name: Optional[str] = None
    code: str
    address: Optional[str] = None
    timezone: str = "Asia/Kolkata"


class OrganizationUpdate(BaseModel):
    name: Optional[str] = None
    legal_name: Optional[str] = None
    address: Optional[str] = None
    timezone: Optional[str] = None


class OrganizationOut(BaseModel):
    id: uuid.UUID
    name: str
    legal_name: Optional[str]
    code: str
    address: Optional[str]
    timezone: str
    is_active: bool

    class Config:
        from_attributes = True


class DepartmentCreate(BaseModel):
    organization_id: uuid.UUID
    parent_department_id: Optional[uuid.UUID] = None
    name: str
    code: str


class DepartmentUpdate(BaseModel):
    name: Optional[str] = None
    parent_department_id: Optional[uuid.UUID] = None


class DepartmentOut(BaseModel):
    id: uuid.UUID
    organization_id: uuid.UUID
    parent_department_id: Optional[uuid.UUID]
    name: str
    code: str
    is_active: bool

    class Config:
        from_attributes = True
