"""
Authentication REST Router
Endpoints for login, logout, identity inspection, and credential updates.
"""

import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.models.user import User
from backend.app.schemas.auth import (
    LoginRequest,
    TokenResponse,
    UserInfo,
    PasswordChangeRequest,
)
from backend.app.core.auth import get_current_user, get_current_token
from backend.app.services.auth_service import auth_service
from backend.app.core.security import get_password_hash

logger = logging.getLogger("auth_router")
router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Official User Login",
    description="Authenticates official credentials and returns signed JWT access token with role permissions."
)
def login(
    req: LoginRequest,
    db: Session = Depends(get_db)
):
    user = auth_service.authenticate_user(
        db=db,
        username_or_email=req.username_or_email,
        password=req.password
    )
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Optional role check if client explicitly asked for a specific role
    if req.role:
        expected = req.role.strip().lower()
        actual = user.canonical_role.lower()
        if expected != actual and expected not in actual:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"User '{user.username}' does not hold the requested role '{req.role}'.",
            )

    token_response = auth_service.create_user_token(user)
    logger.info(f"User '{user.username}' logged in successfully as {user.canonical_role}.")
    return token_response


@router.post(
    "/logout",
    summary="Official User Logout",
    description="Revokes the active JWT access token and terminates the session."
)
def logout(
    token: str = Depends(get_current_token),
    current_user: User = Depends(get_current_user),
):
    auth_service.logout_token(token)
    logger.info(f"User '{current_user.username}' logged out. Token revoked.")
    return {
        "success": True,
        "message": f"Session successfully terminated for user '{current_user.username}'. Token has been revoked.",
    }


@router.get(
    "/me",
    summary="Get Current User Profile & Role",
    description="Retrieves authenticated user details and active permissions."
)
def get_current_user_profile(
    current_user: User = Depends(get_current_user),
):
    return {
        "id": current_user.id,
        "username": current_user.username,
        "email": current_user.email,
        "full_name": current_user.full_name,
        "role": current_user.canonical_role,
        "department": current_user.department,
        "is_active": current_user.is_active,
        "permissions": auth_service.get_user_permissions(current_user),
    }


@router.post(
    "/change-password",
    summary="Change Password",
    description="Allows authenticated user to update their password with strength validation."
)
def change_password(
    req: PasswordChangeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not current_user.verify_password(req.current_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password verification failed.",
        )

    current_user.set_password(req.new_password)
    db.commit()
    logger.info(f"Password updated successfully for user '{current_user.username}'.")
    return {
        "success": True,
        "message": "Password updated successfully. Please use the new password for future logins.",
    }
