"""
Identity & RBAC core.

Tenant       -> top-level organization/customer boundary
User         -> belongs to exactly one Tenant
Role         -> named permission bundle, scoped to a Tenant (or global)
Permission   -> atomic action string, e.g. "employee:create", "invoice:approve"
user_roles / role_permissions -> many-to-many association tables
"""
import uuid

from sqlalchemy import Column, String, ForeignKey, Table, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base, BaseModel, TenantBaseModel

user_roles = Table(
    "user_roles",
    Base.metadata,
    Column("user_id", UUID(as_uuid=True), ForeignKey("users.id"), primary_key=True),
    Column("role_id", UUID(as_uuid=True), ForeignKey("roles.id"), primary_key=True),
)

role_permissions = Table(
    "role_permissions",
    Base.metadata,
    Column("role_id", UUID(as_uuid=True), ForeignKey("roles.id"), primary_key=True),
    Column("permission_id", UUID(as_uuid=True), ForeignKey("permissions.id"), primary_key=True),
)


class Tenant(BaseModel):
    __tablename__ = "tenants"

    name = Column(String(255), nullable=False)
    slug = Column(String(100), unique=True, nullable=False, index=True)


class User(TenantBaseModel):
    __tablename__ = "users"
    __table_args__ = (UniqueConstraint("tenant_id", "email", name="uq_user_tenant_email"),)

    email = Column(String(255), nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    is_superuser = Column(String(10), default="false")  # platform-level, not tenant admin

    roles = relationship("Role", secondary=user_roles, back_populates="users")


class Role(TenantBaseModel):
    __tablename__ = "roles"
    __table_args__ = (UniqueConstraint("tenant_id", "name", name="uq_role_tenant_name"),)

    name = Column(String(100), nullable=False)  # e.g. "Admin", "HR Manager", "Sales Rep"
    description = Column(String(500), nullable=True)

    users = relationship("User", secondary=user_roles, back_populates="roles")
    permissions = relationship("Permission", secondary=role_permissions, back_populates="roles")


class Permission(BaseModel):
    """Permissions are global (not tenant-scoped) — they represent code-level capabilities."""
    __tablename__ = "permissions"

    code = Column(String(150), unique=True, nullable=False, index=True)  # "employee:create"
    module = Column(String(100), nullable=False)  # "employee", "inventory", ...
    description = Column(String(500), nullable=True)

    roles = relationship("Role", secondary=role_permissions, back_populates="permissions")
