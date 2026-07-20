"""
Shared test fixtures.

DATABASE_URL/STORAGE_ROOT are set BEFORE any `app.*` import, since
app.core.database creates its engine at import time from settings that
read the environment once. This is why the env vars are set at module
level here, above the imports — conftest.py is always loaded before any
test module, so this ordering is guaranteed by pytest.

Tables are created once per test session against a throwaway SQLite file
and dropped at the end. Tests don't get a fresh DB each — they get a
fresh, uniquely-slugged Tenant (see `tenant` fixture), and multi-tenancy
isolation (every query filtered by tenant_id) keeps tests from seeing
each other's data, the same guarantee that protects real tenants from
each other in production.
"""
import os
import uuid

os.environ.setdefault("DATABASE_URL", "sqlite:///./test_pytest.db")
os.environ.setdefault("STORAGE_ROOT", "./test_storage_data")

import pytest
from fastapi.testclient import TestClient

from app.core.database import Base, engine, SessionLocal
from app.main import app
from app.models import (  # noqa: F401 -- registers every table on Base.metadata
    identity, organization, employee, crm, inventory, procurement, sales,
    billing, accounting, attendance, leave, payroll, platform,
)
from app.models.identity import Tenant, User, Role, Permission


@pytest.fixture(scope="session", autouse=True)
def _tables():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)
    for path in ("./test_pytest.db",):
        if os.path.exists(path):
            os.remove(path)


@pytest.fixture(autouse=True)
def _reset_cache():
    """
    The cache backend (also used for rate limiting) is a process-wide
    singleton. Without resetting it, one test's rate-limit hits or cached
    reads would leak into the next test — e.g. a login rate-limit test
    would exhaust the shared bucket for every later test using the same
    TestClient (same client IP). Clearing before each test keeps tests
    independent, matching how separate real clients wouldn't share state.
    """
    from app.core.cache import get_cache, InMemoryCacheBackend
    backend = get_cache()
    if isinstance(backend, InMemoryCacheBackend):
        backend._store.clear()
    yield


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def tenant(db):
    t = Tenant(id=uuid.uuid4(), name="Test Tenant", slug=f"tenant-{uuid.uuid4().hex[:10]}")
    db.add(t)
    db.commit()
    return t


def _grant_permissions(db, tenant_id, user, codes):
    perms = []
    for code in codes:
        p = db.query(Permission).filter(Permission.code == code).first()
        if not p:
            p = Permission(id=uuid.uuid4(), code=code, module=code.split(":")[0])
            db.add(p)
            db.commit()
        perms.append(p)
    role = Role(id=uuid.uuid4(), tenant_id=tenant_id, name=f"role-{uuid.uuid4().hex[:6]}")
    role.permissions = perms
    db.add(role)
    db.commit()
    user.roles = [role]
    db.commit()


@pytest.fixture
def auth(client, db, tenant):
    """
    Returns a factory: auth(permissions=[...]) -> (headers, user_id).
    Registers a fresh user in `tenant`, grants the requested permission
    codes via a throwaway role, logs in, and returns bearer auth headers.
    """
    def _make(permissions=None, email=None):
        email = email or f"user-{uuid.uuid4().hex[:10]}@test.com"
        r = client.post("/api/v1/auth/register", json={
            "tenant_slug": tenant.slug, "email": email, "password": "Passw0rd!", "full_name": "Test User",
        })
        assert r.status_code == 201, r.text
        user_id = r.json()["id"]

        if permissions:
            user = db.query(User).filter(User.id == uuid.UUID(user_id)).first()
            _grant_permissions(db, tenant.id, user, permissions)

        r = client.post("/api/v1/auth/login", json={
            "tenant_slug": tenant.slug, "email": email, "password": "Passw0rd!",
        })
        assert r.status_code == 200, r.text
        token = r.json()["access_token"]
        return {"Authorization": f"Bearer {token}"}, user_id

    return _make
