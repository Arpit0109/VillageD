"""
FastAPI Authentication & RBAC Dependencies
Enforces secure Bearer token verification, user retrieval,
and strict Role-Based Access Control (RBAC) at the API level.
"""

import logging
from typing import List, Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import jwt
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.models.user import User
from backend.app.core.security import (
    decode_access_token,
    is_token_revoked,
    normalize_role,
    ROLE_ADMIN,
    ROLE_OFFICER,
)

logger = logging.getLogger("auth_dependency")

# HTTP Bearer scheme (handles Authorization: Bearer <token>)
security_bearer = HTTPBearer(auto_error=False)


def get_current_token(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_bearer),
) -> str:
    """Extracts raw JWT token string from Bearer header."""
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Missing Bearer token in Authorization header.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = credentials.credentials
    if is_token_revoked(token):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session has been terminated. Token has been revoked via logout.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return token


def get_current_user(
    token: str = Depends(get_current_token),
    db: Session = Depends(get_db),
) -> User:
    """
    Validates token cryptographically, checks expiration, and retrieves active User from database.
    Raises 401 Unauthorized if invalid.
    """
    try:
        payload = decode_access_token(token)
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired. Please re-authenticate.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except jwt.PyJWTError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid authentication token: {str(e)}",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = payload.get("user_id")
    username = payload.get("sub")

    if not user_id and not username:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token payload is missing user identification.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = None
    if user_id:
        user = db.query(User).filter(User.id == user_id).first()
    if not user and username:
        user = db.query(User).filter(User.username == username).first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User associated with token no longer exists.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive. Please contact District IT Administration.",
        )

    return user


def get_optional_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_bearer),
    db: Session = Depends(get_db),
) -> Optional[User]:
    """
    Optional user dependency for public-compatible read endpoints.
    Returns User if valid token is provided, or None if absent.
    """
    if not credentials or not credentials.credentials:
        return None
    token = credentials.credentials
    if is_token_revoked(token):
        return None
    try:
        payload = decode_access_token(token)
        user_id = payload.get("user_id")
        if user_id:
            return db.query(User).filter(User.id == user_id, User.is_active == True).first()
    except Exception:
        return None
    return None


class RoleChecker:
    """
    Enforces that current user belongs to one of the authorized roles.
    Raises 403 Forbidden if user lacks required role.
    """
    def __init__(self, allowed_roles: List[str]):
        self.allowed_roles = [normalize_role(r) for r in allowed_roles]

    def __call__(self, current_user: User = Depends(get_current_user)) -> User:
        user_role = current_user.canonical_role
        if user_role not in self.allowed_roles:
            logger.warning(
                f"Unauthorized access attempt by user {current_user.username} (Role: {user_role}). "
                f"Required one of: {self.allowed_roles}"
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Operation not permitted. Requires role: {', '.join(self.allowed_roles)}. Your role is: {user_role}.",
            )
        return current_user


# Role Dependency Shortcuts
require_administrator = RoleChecker([ROLE_ADMIN])
require_officer_or_admin = RoleChecker([ROLE_ADMIN, ROLE_OFFICER])
