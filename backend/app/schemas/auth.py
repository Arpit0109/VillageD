"""
Pydantic Schemas for Authentication and Administration
Validates all inputs for login, user management, password updates,
and data quality audits.
"""

import re
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, EmailStr, field_validator
from backend.app.core.security import validate_password_strength, normalize_role, ROLE_ADMIN, ROLE_OFFICER


class LoginRequest(BaseModel):
    username_or_email: str = Field(..., min_length=3, max_length=100, description="Username or official email address")
    password: str = Field(..., min_length=1, description="Official password")
    role: Optional[str] = Field(None, description="Optional role claim requested")

    @field_validator("username_or_email")
    @classmethod
    def clean_identifier(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Username or email cannot be whitespace.")
        return v


class UserInfo(BaseModel):
    id: int
    username: str
    email: str
    full_name: Optional[str] = None
    role: str
    department: Optional[str] = None
    is_active: bool = True


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in_seconds: int
    user: UserInfo
    permissions: List[str]


class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr = Field(...)
    password: str = Field(..., min_length=8, max_length=100)
    full_name: str = Field(..., min_length=2, max_length=100)
    role: str = Field(ROLE_OFFICER, description="Administrator or Officer")
    department: Optional[str] = Field("Rural Development & Panchayati Raj", max_length=100)

    @field_validator("username")
    @classmethod
    def validate_username(cls, v: str) -> str:
        v = v.strip()
        if not re.match(r"^[a-zA-Z0-9_.-]+$", v):
            raise ValueError("Username may only contain alphanumeric characters, underscores, dots, and hyphens.")
        return v

    @field_validator("role")
    @classmethod
    def validate_role(cls, v: str) -> str:
        return normalize_role(v)

    @field_validator("password")
    @classmethod
    def validate_pwd(cls, v: str) -> str:
        if not validate_password_strength(v):
            raise ValueError(
                "Password must be at least 8 characters long and contain at least one uppercase letter, "
                "one lowercase letter, one digit, and one special character."
            )
        return v


class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    full_name: Optional[str] = Field(None, min_length=2, max_length=100)
    role: Optional[str] = None
    department: Optional[str] = Field(None, max_length=100)
    is_active: Optional[bool] = None
    new_password: Optional[str] = None

    @field_validator("role")
    @classmethod
    def validate_role_if_present(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            return normalize_role(v)
        return v

    @field_validator("new_password")
    @classmethod
    def validate_pwd_if_present(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            if not validate_password_strength(v):
                raise ValueError(
                    "New password must be at least 8 characters long and contain at least one uppercase letter, "
                    "one lowercase letter, one digit, and one special character."
                )
        return v


class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    full_name: Optional[str] = None
    role: str
    department: Optional[str] = None
    is_active: bool
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class PasswordChangeRequest(BaseModel):
    current_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=8)

    @field_validator("new_password")
    @classmethod
    def validate_pwd(cls, v: str) -> str:
        if not validate_password_strength(v):
            raise ValueError(
                "New password must be at least 8 characters long and contain at least one uppercase letter, "
                "one lowercase letter, one digit, and one special character."
            )
        return v


class DataQualityAuditResponse(BaseModel):
    total_villages_audited: int
    rural_talukas_count: int
    data_completeness_pct: float
    missing_amenities_count: int
    demographic_consistency_status: str
    coordinate_sanity_status: str
    coordinate_bounds_verified: bool
    total_records_with_outliers: int
    quality_grade: str
    details: Dict[str, Any]


class ModelEvaluationAuditResponse(BaseModel):
    evaluation_date: str
    models_audited: int
    xgboost_priority_regressor: Dict[str, Any]
    distilbert_complaint_classifier: Dict[str, Any]
    ortools_knapsack_optimizer: Dict[str, Any]
    shap_explainability_engine: Dict[str, Any]
    dbscan_spatial_clusterer: Dict[str, Any]
    compliance_statement: str


class OfficerPermissionsResponse(BaseModel):
    role: str
    user_name: str
    department: str
    authorized_actions: List[str]
    restricted_actions: List[str]
    administrative_contact: str
