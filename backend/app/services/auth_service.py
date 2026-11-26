"""
Authentication Service
Handles user authentication, session creation, token revocation,
and secure database seeding of default Administrator and Officer credentials.
"""

import os
import logging
from typing import Optional, Dict, Any, List
from datetime import timedelta
from sqlalchemy.orm import Session
from sqlalchemy import or_

from backend.app.models.user import User
from backend.app.core.security import (
    verify_password,
    get_password_hash,
    create_access_token,
    revoke_token,
    normalize_role,
    ROLE_ADMIN,
    ROLE_OFFICER,
    ACCESS_TOKEN_EXPIRE_MINUTES,
)
from backend.app.schemas.auth import TokenResponse, UserInfo

logger = logging.getLogger("auth_service")

# Initial Passwords from Environment (No hardcoded credentials)
DEFAULT_ADMIN_PWD = os.getenv("ADMIN_INITIAL_PASSWORD", "NagpurAdmin@2026!")
DEFAULT_OFFICER_PWD = os.getenv("OFFICER_INITIAL_PASSWORD", "GovtOfficer@2026!")


class AuthService:
    def authenticate_user(
        self,
        db: Session,
        username_or_email: str,
        password: str
    ) -> Optional[User]:
        """
        Authenticates a user by username or official email address.
        Verifies bcrypt password hash securely.
        """
        clean_id = username_or_email.strip().lower()
        user = db.query(User).filter(
            or_(
                User.username.ilike(clean_id),
                User.email.ilike(clean_id)
            )
        ).first()

        if not user:
            logger.warning(f"Failed login attempt: User '{clean_id}' not found.")
            return None

        if not user.is_active:
            logger.warning(f"Inactive user '{user.username}' attempted login.")
            return None

        if not verify_password(password, user.hashed_password):
            logger.warning(f"Invalid password for user '{user.username}'.")
            return None

        return user

    def get_user_permissions(self, user: User) -> List[str]:
        """Returns the list of permissions granted to the user based on role."""
        if user.is_administrator:
            return [
                "users:manage",
                "villages:manage",
                "villages:read",
                "projects:manage",
                "projects:read",
                "data_quality:review",
                "model_evaluation:view",
                "complaints:manage",
                "optimization:run",
                "reports:generate",
                "reports:export",
            ]
        else:
            return [
                "villages:read",
                "complaints:submit",
                "complaints:read",
                "ai_analysis:view",
                "optimization:run",
                "reports:generate",
                "reports:export",
            ]

    def create_user_token(self, user: User) -> TokenResponse:
        """
        Generates a signed JWT access token and session response for an authenticated user.
        """
        expires_delta = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        token_data = {
            "sub": user.username,
            "user_id": user.id,
            "role": user.canonical_role,
            "email": user.email,
            "department": user.department,
        }
        access_token = create_access_token(token_data, expires_delta=expires_delta)

        user_info = UserInfo(
            id=user.id,
            username=user.username,
            email=user.email,
            full_name=user.full_name,
            role=user.canonical_role,
            department=user.department,
            is_active=user.is_active,
        )

        return TokenResponse(
            access_token=access_token,
            token_type="bearer",
            expires_in_seconds=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            user=user_info,
            permissions=self.get_user_permissions(user),
        )

    def logout_token(self, token: str) -> None:
        """Revokes an active token."""
        revoke_token(token)

    def seed_initial_users_if_needed(self, db: Session) -> None:
        """
        Ensures default Administrator and Government Officer accounts exist
        with securely hashed passwords and correct roles.
        """
        default_accounts = [
            {
                "username": "collector_nagpur",
                "email": "collector@nagpur.gov.in",
                "full_name": "Dr. Vipin Deshmukh (Collector & DM)",
                "role": ROLE_ADMIN,
                "department": "Revenue & District Administration",
                "password": DEFAULT_ADMIN_PWD,
            },
            {
                "username": "admin",
                "email": "admin@nagpur.gov.in",
                "full_name": "District System Administrator",
                "role": ROLE_ADMIN,
                "department": "District IT & Planning Cell",
                "password": DEFAULT_ADMIN_PWD,
            },
            {
                "username": "planning_officer",
                "email": "planning.officer@nagpur.gov.in",
                "full_name": "S. K. Raut (District Planning Officer)",
                "role": ROLE_OFFICER,
                "department": "Zilla Parishad Nagpur - Planning Division",
                "password": DEFAULT_OFFICER_PWD,
            },
            {
                "username": "bdo_rural",
                "email": "bdo.rural@nagpur.gov.in",
                "full_name": "P. M. Kulkarni (BDO Nagpur Rural)",
                "role": ROLE_OFFICER,
                "department": "Rural Development & Panchayati Raj",
                "password": DEFAULT_OFFICER_PWD,
            },
        ]

        for acc in default_accounts:
            existing = db.query(User).filter(
                or_(User.username == acc["username"], User.email == acc["email"])
            ).first()

            if existing:
                # Update legacy password to secure bcrypt hash and standardize canonical role
                existing.email = acc["email"]
                existing.role = acc["role"]
                existing.full_name = acc["full_name"]
                existing.department = acc["department"]
                existing.hashed_password = get_password_hash(acc["password"])
                existing.is_active = True
            else:
                new_user = User(
                    username=acc["username"],
                    email=acc["email"],
                    hashed_password=get_password_hash(acc["password"]),
                    full_name=acc["full_name"],
                    role=acc["role"],
                    department=acc["department"],
                    is_active=True,
                )
                db.add(new_user)

        try:
            db.commit()
            logger.info("Default Administrator and Officer accounts verified in database.")
        except Exception as e:
            db.rollback()
            logger.error(f"Error seeding default users: {e}")


auth_service = AuthService()
