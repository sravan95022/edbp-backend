"""
Employee module.

Employee is distinct from User: not every employee needs system login
(e.g. a factory worker on the payroll may never log in), and not every
User is necessarily an employee (e.g. an external CRM-only user, in
future). user_id is therefore optional and nullable.
"""
import enum

from sqlalchemy import Column, String, ForeignKey, Date, Enum
from sqlalchemy.dialects.postgresql import UUID

from app.core.database import TenantBaseModel


class EmploymentStatus(str, enum.Enum):
    ACTIVE = "active"
    ON_LEAVE = "on_leave"
    SUSPENDED = "suspended"
    TERMINATED = "terminated"


class Employee(TenantBaseModel):
    __tablename__ = "employees"

    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True, index=True)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=False, index=True)
    department_id = Column(UUID(as_uuid=True), ForeignKey("departments.id"), nullable=True, index=True)
    manager_id = Column(UUID(as_uuid=True), ForeignKey("employees.id"), nullable=True)

    employee_code = Column(String(50), nullable=False, index=True)  # e.g. "EMP-0001"
    full_name = Column(String(255), nullable=False)
    email = Column(String(255), nullable=False)
    phone = Column(String(30), nullable=True)
    designation = Column(String(150), nullable=True)  # e.g. "Senior Backend Engineer"
    date_of_joining = Column(Date, nullable=False)
    status = Column(Enum(EmploymentStatus), default=EmploymentStatus.ACTIVE, nullable=False)
