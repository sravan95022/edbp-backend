"""
Organization module.

An Organization is the top structural unit inside a tenant (a tenant may
run multiple legal entities/branches). Department belongs to an
Organization and supports a self-referencing parent for org-chart trees.
Employee (next module) references Department.
"""
from sqlalchemy import Column, String, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import TenantBaseModel


class Organization(TenantBaseModel):
    __tablename__ = "organizations"

    name = Column(String(255), nullable=False)
    legal_name = Column(String(255), nullable=True)
    code = Column(String(50), nullable=False, index=True)  # short code, e.g. "HQ", "IN-01"
    address = Column(Text, nullable=True)
    timezone = Column(String(50), default="Asia/Kolkata")

    departments = relationship("Department", back_populates="organization", cascade="all, delete-orphan")


class Department(TenantBaseModel):
    __tablename__ = "departments"

    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=False, index=True)
    parent_department_id = Column(UUID(as_uuid=True), ForeignKey("departments.id"), nullable=True)
    name = Column(String(255), nullable=False)
    code = Column(String(50), nullable=False)

    organization = relationship("Organization", back_populates="departments")
    parent = relationship("Department", remote_side="Department.id", backref="children")
