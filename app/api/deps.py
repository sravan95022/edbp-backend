"""
Shared FastAPI dependencies.

get_current_user   -> decodes JWT, loads the User (already tenant-scoped)
require_permission  -> RBAC guard factory, use as:
                          @router.post(..., dependencies=[Depends(require_permission("employee:create"))])
"""
import uuid

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decode_token
from app.models.identity import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_token(token)
        if payload.get("type") != "access":
            raise credentials_exception
        user_id = payload.get("sub")
        tenant_id = payload.get("tenant_id")
        if user_id is None or tenant_id is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    user = (
        db.query(User)
        .filter(User.id == uuid.UUID(user_id), User.tenant_id == uuid.UUID(tenant_id))
        .first()
    )
    if user is None or not user.is_active:
        raise credentials_exception
    return user


def get_current_tenant_id(current_user: User = Depends(get_current_user)) -> uuid.UUID:
    """Convenience dependency — most module routes only need the tenant id,
    not the full user object, to build their tenant-scoped repository."""
    return current_user.tenant_id


def require_permission(permission_code: str):
    """Returns a dependency that 403s unless current_user holds the permission
    (directly via any assigned role)."""

    def _check(current_user: User = Depends(get_current_user)) -> User:
        codes = {p.code for role in current_user.roles for p in role.permissions}
        if permission_code not in codes:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Missing required permission: {permission_code}",
            )
        return current_user

    return _check
