"""
Database engine + session handling.

Multi-tenancy strategy: shared database, discriminator column (tenant_id).
Every tenant-scoped table inherits TenantBaseModel, which enforces tenant_id
at the model level. Repository layer is responsible for always filtering by
the current tenant — see app/repositories/base.py.
"""
import uuid
from datetime import datetime
from typing import Generator

from sqlalchemy import create_engine, Column, DateTime, Boolean, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import sessionmaker, declarative_base, Session

from app.core.config import settings

engine = create_engine(
    settings.DATABASE_URL,
    pool_size=settings.DB_POOL_SIZE,
    max_overflow=settings.DB_MAX_OVERFLOW,
    echo=settings.DB_ECHO,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency — yields a request-scoped DB session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class BaseModel(Base):
    """Common columns for every table: UUID PK + audit timestamps."""
    __abstract__ = True

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)


class TenantBaseModel(BaseModel):
    """
    Base for every business-domain table (Employee, Customer, Invoice, ...).
    tenant_id is indexed and must be included in every query — the
    TenantRepository base class in app/repositories/base.py enforces this
    so individual services can't accidentally leak cross-tenant data.
    """
    __abstract__ = True

    tenant_id = Column(UUID(as_uuid=True), nullable=False, index=True)
