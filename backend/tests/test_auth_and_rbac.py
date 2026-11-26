"""
Test Suite for Authentication and Role-Based Access Control (RBAC)
Tests:
1. Password hashing (bcrypt salt uniqueness, verification, non-plaintext)
2. Input validation for credentials and passwords
3. User login flow for Administrator and Officer
4. Token handling, expiration, and session revocation on logout
5. RBAC authorization (401 on missing auth, 403 on role mismatch, 200 on authorized)
6. Admin-only endpoints: user management CRUD, data quality audit, model evaluation
7. Officer-permitted endpoints: villages, complaints, AI analysis, optimization, reports
"""

import pytest
from datetime import timedelta
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.database import SessionLocal
from backend.app.models.user import User
from backend.app.core.security import (
    get_password_hash,
    verify_password,
    validate_password_strength,
    create_access_token,
    ROLE_ADMIN,
    ROLE_OFFICER,
)
from backend.app.services.auth_service import DEFAULT_ADMIN_PWD, DEFAULT_OFFICER_PWD

client = TestClient(app)


# ==========================================
# 1. PASSWORD HASHING & INPUT VALIDATION
# ==========================================

def test_bcrypt_password_hashing():
    pwd = "GovtSecurePassword@2026"
    hash1 = get_password_hash(pwd)
    hash2 = get_password_hash(pwd)

    # Hashes must start with standard bcrypt header
    assert hash1.startswith("$2b$")
    assert hash2.startswith("$2b$")

    # Hashes must be unique due to random salt
    assert hash1 != hash2

    # Verification must succeed for valid password
    assert verify_password(pwd, hash1) is True
    assert verify_password(pwd, hash2) is True

    # Verification must fail for incorrect password
    assert verify_password("WrongPassword123!", hash1) is False
    assert verify_password("", hash1) is False


def test_password_strength_validation():
    # Valid passwords
    assert validate_password_strength("NagpurAdmin@2026!") is True
    assert validate_password_strength("GovtOfficer#9876") is True

    # Invalid: too short (< 8)
    assert validate_password_strength("Ab1!xyz") is False
    # Invalid: no uppercase
    assert validate_password_strength("govtofficer@2026") is False
    # Invalid: no lowercase
    assert validate_password_strength("GOVTOFFICER@2026") is False
    # Invalid: no digit
    assert validate_password_strength("GovtOfficer@Nagpur") is False
    # Invalid: no special character
    assert validate_password_strength("GovtOfficer2026") is False


# ==========================================
# 2. LOGIN & TOKEN AUTHENTICATION
# ==========================================

def test_administrator_login_success():
    res = client.post("/api/auth/login", json={
        "username_or_email": "admin@nagpur.gov.in",
        "password": DEFAULT_ADMIN_PWD,
    })
    assert res.status_code == 200
    data = res.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["role"] == ROLE_ADMIN
    assert "users:manage" in data["permissions"]
    assert "data_quality:review" in data["permissions"]


def test_officer_login_success():
    res = client.post("/api/auth/login", json={
        "username_or_email": "planning.officer@nagpur.gov.in",
        "password": DEFAULT_OFFICER_PWD,
    })
    assert res.status_code == 200
    data = res.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["role"] == ROLE_OFFICER
    assert "villages:read" in data["permissions"]
    assert "complaints:submit" in data["permissions"]
    assert "optimization:run" in data["permissions"]
    assert "users:manage" not in data["permissions"]


def test_login_invalid_credentials():
    # Incorrect password
    res1 = client.post("/api/auth/login", json={
        "username_or_email": "admin@nagpur.gov.in",
        "password": "CompletelyWrongPassword123!",
    })
    assert res1.status_code == 401
    assert "Invalid username/email or password" in res1.json()["detail"]

    # Non-existent user
    res2 = client.post("/api/auth/login", json={
        "username_or_email": "nonexistent.officer@nagpur.gov.in",
        "password": "SomePassword123!",
    })
    assert res2.status_code == 401


# ==========================================
# 3. SESSION INSPECTION & LOGOUT REVOCATION
# ==========================================

def test_auth_me_and_logout_revocation():
    # 1. Login as Officer
    login_resp = client.post("/api/auth/login", json={
        "username_or_email": "planning_officer",
        "password": DEFAULT_OFFICER_PWD,
    })
    assert login_resp.status_code == 200
    token = login_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Get profile via /api/auth/me
    me_resp = client.get("/api/auth/me", headers=headers)
    assert me_resp.status_code == 200
    me_data = me_resp.json()
    assert me_data["username"] == "planning_officer"
    assert me_data["role"] == ROLE_OFFICER

    # 3. Logout via /api/auth/logout
    logout_resp = client.post("/api/auth/logout", headers=headers)
    assert logout_resp.status_code == 200
    assert logout_resp.json()["success"] is True

    # 4. Attempt to use revoked token -> Must be rejected with 401
    me_after_logout = client.get("/api/auth/me", headers=headers)
    assert me_after_logout.status_code == 401
    assert "revoked" in me_after_logout.json()["detail"].lower()


# ==========================================
# 4. ROLE-BASED ACCESS CONTROL (RBAC)
# ==========================================

def test_rbac_admin_endpoints_require_authentication():
    # Unauthenticated calls to admin routes must yield 401 Unauthorized
    assert client.get("/api/admin/users").status_code == 401
    assert client.get("/api/admin/data-quality").status_code == 401
    assert client.get("/api/admin/model-evaluation").status_code == 401
    assert client.post("/api/admin/villages", json={}).status_code == 401


def test_rbac_officer_forbidden_from_admin_endpoints():
    # Login as Government Officer
    officer_resp = client.post("/api/auth/login", json={
        "username_or_email": "planning.officer@nagpur.gov.in",
        "password": DEFAULT_OFFICER_PWD,
    })
    assert officer_resp.status_code == 200
    officer_token = officer_resp.json()["access_token"]
    officer_headers = {"Authorization": f"Bearer {officer_token}"}

    # Officer trying to access Administrator endpoints MUST receive 403 Forbidden
    res_users = client.get("/api/admin/users", headers=officer_headers)
    assert res_users.status_code == 403
    assert "Operation not permitted" in res_users.json()["detail"]

    res_dq = client.get("/api/admin/data-quality", headers=officer_headers)
    assert res_dq.status_code == 403

    res_me = client.get("/api/admin/model-evaluation", headers=officer_headers)
    assert res_me.status_code == 403

    res_create_v = client.post("/api/admin/villages", json={"village_code": "V9999", "village_name": "Test"}, headers=officer_headers)
    assert res_create_v.status_code == 403


def test_rbac_administrator_allowed_on_admin_endpoints():
    # Login as Administrator
    admin_resp = client.post("/api/auth/login", json={
        "username_or_email": "admin@nagpur.gov.in",
        "password": DEFAULT_ADMIN_PWD,
    })
    assert admin_resp.status_code == 200
    admin_token = admin_resp.json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    # 1. Admin can review data quality
    res_dq = client.get("/api/admin/data-quality", headers=admin_headers)
    assert res_dq.status_code == 200
    dq_data = res_dq.json()
    assert dq_data["total_villages_audited"] >= 1859
    assert dq_data["rural_talukas_count"] == 13
    assert dq_data["data_completeness_pct"] >= 95.0
    assert dq_data["coordinate_bounds_verified"] is True

    # 2. Admin can view model evaluations
    res_me = client.get("/api/admin/model-evaluation", headers=admin_headers)
    assert res_me.status_code == 200
    me_data = res_me.json()
    assert me_data["models_audited"] == 5
    assert "xgboost_priority_regressor" in me_data
    assert "distilbert_complaint_classifier" in me_data
    assert "ortools_knapsack_optimizer" in me_data

    # 3. Admin can list users
    res_users = client.get("/api/admin/users", headers=admin_headers)
    assert res_users.status_code == 200
    assert len(res_users.json()) >= 4


# ==========================================
# 5. OFFICER AUTHORIZED CAPABILITIES
# ==========================================

def test_officer_authorized_operations():
    # Login as Officer
    officer_resp = client.post("/api/auth/login", json={
        "username_or_email": "planning.officer@nagpur.gov.in",
        "password": DEFAULT_OFFICER_PWD,
    })
    token = officer_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Officer permissions inspection
    res_perm = client.get("/api/officer/permissions", headers=headers)
    assert res_perm.status_code == 200
    perm_data = res_perm.json()
    assert perm_data["role"] == ROLE_OFFICER
    assert len(perm_data["authorized_actions"]) >= 5

    # 2. Officer summary dashboard
    res_sum = client.get("/api/officer/dashboard-summary", headers=headers)
    assert res_sum.status_code == 200
    sum_data = res_sum.json()
    assert sum_data["rural_scope"]["talukas_count"] == 13
    assert sum_data["rural_scope"]["villages_total"] >= 1859

    # 3. View village information
    res_village = client.get("/api/villages/1", headers=headers)
    assert res_village.status_code == 200

    # 4. Submit citizen complaint
    res_complaint = client.post("/api/complaints", json={
        "village_id": 1,
        "raw_text": "Drinking water pipeline leak causing acute water shortage in ward 2.",
        "citizen_name": "Kishore Deshmukh",
        "category": "Water"
    }, headers=headers)
    assert res_complaint.status_code == 201

    # 5. Run optimization
    res_opt = client.post("/api/optimization/run", json={
        "budget": 5000000.0,
        "selected_sectors": ["Water", "Roads"]
    }, headers=headers)
    assert res_opt.status_code == 200

    # 6. Generate report
    res_rep = client.post("/api/reports/generate", json={
        "village_id": 1,
        "sector": "All",
        "time_period": "FY 2024-25",
        "budget_scenario": "₹50 Lakh Baseline",
        "format": "json"
    }, headers=headers)
    assert res_rep.status_code == 200


# ==========================================
# 6. ADMIN USER MANAGEMENT CRUD
# ==========================================

def test_admin_user_crud_lifecycle():
    # Login as Administrator
    admin_resp = client.post("/api/auth/login", json={
        "username_or_email": "admin@nagpur.gov.in",
        "password": DEFAULT_ADMIN_PWD,
    })
    admin_headers = {"Authorization": f"Bearer {admin_resp.json()['access_token']}"}

    test_username = "ramtek_bdo_test"
    test_email = "ramtek.bdo.test@nagpur.gov.in"
    test_password = "BdoPassword@2026#"

    # 1. Create new Officer user
    create_resp = client.post("/api/admin/users", json={
        "username": test_username,
        "email": test_email,
        "password": test_password,
        "full_name": "A. B. Patil (Ramtek BDO)",
        "role": "Officer",
        "department": "Panchayat Samiti Ramtek",
    }, headers=admin_headers)
    assert create_resp.status_code == 201
    created_user = create_resp.json()
    new_user_id = created_user["id"]
    assert created_user["username"] == test_username
    assert created_user["role"] == ROLE_OFFICER

    # 2. Verify new user can log in
    new_user_login = client.post("/api/auth/login", json={
        "username_or_email": test_username,
        "password": test_password,
    })
    assert new_user_login.status_code == 200
    assert new_user_login.json()["user"]["username"] == test_username

    # 3. Admin updates user department
    update_resp = client.put(f"/api/admin/users/{new_user_id}", json={
        "department": "District Rural Development Agency (DRDA)"
    }, headers=admin_headers)
    assert update_resp.status_code == 200
    assert update_resp.json()["department"] == "District Rural Development Agency (DRDA)"

    # 4. Admin deletes user
    del_resp = client.delete(f"/api/admin/users/{new_user_id}", headers=admin_headers)
    assert del_resp.status_code == 200
    assert del_resp.json()["success"] is True

    # 5. Verify deleted user cannot log in
    deleted_login = client.post("/api/auth/login", json={
        "username_or_email": test_username,
        "password": test_password,
    })
    assert deleted_login.status_code == 401
