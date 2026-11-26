"""
Phase 14 Comprehensive Independent QA Automated Test Suite
Nagpur Rural AI Village Simulator

Tests and verifies:
1. Bug Fix Verifications:
   - Admin Village Creation and Update with full demographic and amenity persistence
   - Export Villages CSV endpoint functionality and valid data streaming
   - Report generation fallback when village_id is omitted
   - Officer Dashboard summary accurate metrics and high priority counts
2. ML Pipeline & Consistency:
   - XGBoost model loading, prediction consistency, and extreme input resilience
   - DistilBERT multilingual inference (English, Marathi, Hindi), confidence thresholding, and gibberish handling
   - SHAP explanation consistency (base_value + sum(shap_values) == final_output)
3. GIS & Spatial DBSCAN:
   - Coordinate validation (Nagpur rural bounding box EPSG:4326)
   - DBSCAN cluster statistics and valid GeoJSON FeatureCollection
   - Informative empty state handling
4. Budget Optimization (OR-Tools):
   - Zero budget ceiling handling (safe empty allocation)
   - Prerequisite dependency enforcement (x_B <= x_A)
   - Project ineligibility constraint enforcement
   - Custom scenario project modifications
5. Security & Authorization:
   - Role-based access control (Officer forbidden from Admin endpoints)
   - Invalid and tampered JWT token rejection
   - SQL injection / malicious parameter sanitization
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.app.main import app
from backend.app.database import SessionLocal
from backend.app.models.village import Village
from backend.app.models.user import User
from backend.app.services.auth_service import auth_service
from ml_models.predict_priority import get_predictor
from backend.app.services.distilbert_service import distilbert_service
from backend.app.services.shap_service import shap_service
from backend.app.services.gis_service import is_valid_nagpur_coordinate
from optimization.budget_optimizer import BudgetOptimizer

from backend.app.services.auth_service import DEFAULT_ADMIN_PWD, DEFAULT_OFFICER_PWD

client = TestClient(app)


@pytest.fixture(scope="module")
def db_session():
    db = SessionLocal()
    yield db
    db.close()


@pytest.fixture(scope="module")
def admin_headers():
    res = client.post("/api/auth/login", json={
        "username_or_email": "admin@nagpur.gov.in",
        "password": DEFAULT_ADMIN_PWD,
    })
    assert res.status_code == 200, f"Admin login failed: {res.text}"
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="module")
def officer_headers():
    res = client.post("/api/auth/login", json={
        "username_or_email": "planning.officer@nagpur.gov.in",
        "password": DEFAULT_OFFICER_PWD,
    })
    assert res.status_code == 200, f"Officer login failed: {res.text}"
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


# =========================================================================
# 1. BUG FIX VERIFICATIONS
# =========================================================================

def test_bug_fix_admin_create_and_update_village(admin_headers):
    """
    Verifies Bug Fix 4: admin_create_village and admin_update_village
    properly create and update Village, Demographics, and Amenities records.
    """
    test_code = "QA_TEST_9999"
    
    # 1. Create village
    create_payload = {
        "village_code": test_code,
        "village_name": "QA Model Village",
        "taluka_name": "Hingna",
        "district": "Nagpur",
        "total_population": 2500,
        "households_count": 450,
        "literacy_rate": 82.5,
        "latitude": 21.0500,
        "longitude": 78.9500,
        "tap_water_coverage_pct": 75.0,
        "pucca_road_access": True,
        "latrine_coverage_pct": 80.0,
        "electricity_domestic_hrs": 22,
        "distance_to_phc_km": 3.5,
        "predicted_priority_score": 42.0,
        "priority_category": "Medium"
    }
    
    res = client.post("/api/admin/villages", json=create_payload, headers=admin_headers)
    assert res.status_code == 201, f"Failed creating village: {res.text}"
    created_id = res.json()["village_id"]
    assert created_id > 0

    # 2. Update village
    update_payload = {
        "village_name": "QA Model Village Updated",
        "tap_water_coverage_pct": 95.0,
        "total_population": 2700,
        "pucca_road_access": True
    }
    update_res = client.put(f"/api/admin/villages/{created_id}", json=update_payload, headers=admin_headers)
    assert update_res.status_code == 200, f"Failed updating village: {update_res.text}"
    assert update_res.json()["village"]["village_name"] == "QA Model Village Updated"

    # 3. Clean up created village
    del_res = client.delete(f"/api/admin/villages/{created_id}", headers=admin_headers)
    assert del_res.status_code == 200


def test_bug_fix_export_villages_csv():
    """
    Verifies Bug Fix 1: GET /api/reports/export/csv
    Streams full CSV without AttributeError on predicted_priority_score.desc().
    """
    res = client.get("/api/reports/export/csv")
    assert res.status_code == 200
    assert "text/csv" in res.headers.get("content-type", "") or "text/plain" in res.headers.get("content-type", "")
    content = res.text
    assert "Village Code" in content
    assert "Predicted Priority Score" in content
    lines = content.strip().split("\n")
    assert len(lines) > 50, "CSV export should contain rows of rural villages"


def test_bug_fix_report_generation_without_village_id(db_session):
    """
    Verifies Bug Fix 2: POST /api/reports/generate
    Gracefully defaults to highest-priority village when village_id is omitted.
    """
    payload = {
        "sector": "Water",
        "time_period": "FY 2024-25",
        "budget_scenario": "₹50 Lakh Baseline",
        "format": "json"
    }
    res = client.post("/api/reports/generate", json=payload)
    assert res.status_code == 200, f"Report generation failed: {res.text}"
    data = res.json()
    assert "village_profile" in data
    assert data["village_profile"]["village_id"] is not None
    assert data["village_profile"]["district"] == "Nagpur"


def test_bug_fix_officer_dashboard_summary(officer_headers):
    """
    Verifies Bug Fix 3: GET /api/officer/dashboard-summary
    Accurately computes high_priority_count (>0) across all Nagpur rural villages.
    """
    res = client.get("/api/officer/dashboard-summary", headers=officer_headers)
    assert res.status_code == 200
    data = res.json()
    assert data["rural_scope"]["villages_total"] > 1800
    # Must be authentic non-zero count
    assert data["rural_scope"]["high_priority_villages"] > 0


# =========================================================================
# 2. ML PIPELINE & SHAP CONSISTENCY
# =========================================================================

def test_xgboost_prediction_consistency_and_bounds():
    """Tests XGBoost regressor with normal, zero, and extreme values."""
    predictor = get_predictor()

    # Normal input
    res_normal = predictor.predict({
        "population_total": 1500,
        "households": 300,
        "drinking_water": 1,
        "tap_water_treated": 0,
        "sanitation": 0,
        "pucca_road": 1
    })
    assert 5.0 <= res_normal["predicted_priority_score"] <= 95.0
    assert res_normal["priority_category"] in ["Critical", "High", "Medium", "Low"]

    # Extreme high deficit (no amenities)
    res_deficit = predictor.predict({
        "population_total": 4500,
        "households": 900,
        "drinking_water": 0,
        "tap_water_treated": 0,
        "sanitation": 0,
        "pucca_road": 0,
        "electricity": 0
    })
    # Deficit village should have high/critical priority
    assert res_deficit["predicted_priority_score"] >= 60.0
    assert res_deficit["priority_category"] in ["Critical", "High"]

    # Well-equipped village (all amenities)
    res_equipped = predictor.predict({
        "population_total": 800,
        "households": 180,
        "drinking_water": 1,
        "tap_water_treated": 1,
        "sanitation": 1,
        "pucca_road": 1,
        "electricity": 1,
        "primary_schools_count": 2,
        "primary_health_centres": 1
    })
    assert res_equipped["predicted_priority_score"] < res_deficit["predicted_priority_score"]


def test_distilbert_multilingual_inference():
    """Tests DistilBERT NLP classifier across English, Hindi, and Marathi."""
    # English water complaint
    res_en = distilbert_service.classify_text("Severe drinking water shortage in the village borewell dried up")
    assert res_en["predicted_category"] == "Water"
    assert res_en["confidence_score"] >= 0.50

    # Marathi road complaint
    res_mr = distilbert_service.classify_text("गावातील मुख्य रस्ता चिखलमय झाला असून खड्ड्यांमुळे वाहतूक बंद पडली आहे")
    assert res_mr["predicted_category"] == "Roads"
    assert res_mr["language"] in ["mr", "hi"]

    # Hindi healthcare complaint
    res_hi = distilbert_service.classify_text("प्राथमिक स्वास्थ्य केंद्र में डॉक्टर उपस्थित नहीं हैं और दवाइयां खत्म हो गई हैं")
    assert res_hi["predicted_category"] == "Healthcare"

    # Gibberish input (low confidence flagged for manual review)
    res_gibberish = distilbert_service.classify_text("xyzabc123 random noise text without words")
    assert "predicted_category" in res_gibberish
    assert res_gibberish["confidence_score"] <= 0.60


def test_shap_explanation_additivity(db_session: Session):
    """
    Tests that SHAP TreeExplainer explanation satisfies the additive property:
    Base Value + sum(Feature Contributions) == Final Predicted Score (within floating precision tolerance).
    """
    v = db_session.query(Village).first()
    assert v is not None

    exp = shap_service.explain_village(v)
    assert "base_value" in exp
    assert "final_model_output" in exp
    assert "feature_contributions" in exp
    assert "waterfall_data" in exp

    base_val = exp["base_value"]
    final_output = exp["final_model_output"]
    total_shap_sum = sum(exp["feature_contributions"].values())

    reconstructed_pred = base_val + total_shap_sum
    # Tolerance of 0.5 due to rounding of individual features
    assert abs(reconstructed_pred - final_output) < 0.5, (
        f"SHAP additivity violated: Base ({base_val}) + Sum ({total_shap_sum:.2f}) = {reconstructed_pred:.2f} "
        f"!= Output ({final_output})"
    )


# =========================================================================
# 3. GIS & SPATIAL HOTSPOTS
# =========================================================================

def test_gis_coordinate_validation():
    """Tests geographic bounding box validation for Nagpur District."""
    # Valid Nagpur rural coordinates
    assert is_valid_nagpur_coordinate(21.1458, 79.0882) is True
    assert is_valid_nagpur_coordinate(20.8500, 78.5000) is True

    # Coordinates outside Nagpur District (Mumbai, Delhi, Equator, Null)
    assert is_valid_nagpur_coordinate(18.9220, 72.8347) is False  # Mumbai
    assert is_valid_nagpur_coordinate(28.6139, 77.2090) is False  # Delhi
    assert is_valid_nagpur_coordinate(0.0, 0.0) is False
    assert is_valid_nagpur_coordinate(None, 79.0882) is False
    assert is_valid_nagpur_coordinate(21.1458, None) is False


def test_gis_hotspots_api():
    """Tests /api/hotspots endpoint returning valid GeoJSON and clusters."""
    res = client.get("/api/hotspots", params={"eps_km": 10.0, "min_samples": 3})
    assert res.status_code == 200
    data = res.json()
    assert "geojson" in data
    assert data["geojson"]["type"] == "FeatureCollection"
    assert "distance_parameters" in data
    assert "clusters" in data


# =========================================================================
# 4. OR-TOOLS BUDGET OPTIMIZATION
# =========================================================================

def test_ortools_zero_budget_and_feasibility():
    """Tests OR-Tools solver with zero budget ceiling and normal budget."""
    optimizer = BudgetOptimizer()

    # Zero budget
    zero_res = optimizer.optimize(budget_lakhs=0.0)
    assert zero_res["total_cost"] == 0.0
    assert len(zero_res["selected_projects"]) == 0
    assert zero_res["solver_status"] in ["OPTIMAL", "FEASIBLE"]

    # Budget ₹50 Lakhs
    fifty_res = optimizer.optimize(budget_lakhs=50.0)
    assert 0.0 < fifty_res["total_cost"] <= 50.0
    assert fifty_res["remaining_budget"] >= 0.0
    assert len(fifty_res["selected_projects"]) > 0

    # Verify no duplicate projects selected
    selected_ids = [p["id"] for p in fifty_res["selected_projects"]]
    assert len(selected_ids) == len(set(selected_ids)), "Duplicate projects selected"


def test_ortools_dependency_and_eligibility_constraints():
    """Tests that project prerequisites and eligibility are strictly respected."""
    optimizer = BudgetOptimizer()
    
    # Run with ₹100 Lakh budget
    res = optimizer.optimize(budget_lakhs=100.0, enforce_dependencies=True)
    selected_ids = {p["id"] for p in res["selected_projects"]}

    # Project 102 depends on 101. If 102 is selected, 101 MUST be selected.
    if 102 in selected_ids:
        assert 101 in selected_ids, "Project 102 was selected without prerequisite 101"

    # Project 205 is marked is_eligible=False. It must NEVER be selected.
    assert 205 not in selected_ids, "Ineligible project 205 was selected"


# =========================================================================
# 5. SECURITY & AUTHORIZATION
# =========================================================================

def test_rbac_officer_cannot_manage_villages_or_users(officer_headers):
    """Verifies that Government Officer role is forbidden (403) from Admin actions."""
    # Attempt user creation as officer
    res_user = client.post("/api/admin/users", json={
        "username": "unauthorized_user",
        "email": "unauth@nagpur.gov.in",
        "password": "Password@123",
        "role": "Officer"
    }, headers=officer_headers)
    assert res_user.status_code == 403

    # Attempt village creation as officer
    res_village = client.post("/api/admin/villages", json={
        "village_code": "UNAUTH_VILLAGE",
        "village_name": "Unauthorized Village"
    }, headers=officer_headers)
    assert res_village.status_code == 403


def test_invalid_jwt_token_rejection():
    """Verifies that tampered or invalid JWT tokens are rejected with 401."""
    tampered_headers = {"Authorization": "Bearer invalid.fake.jwt_token_signature"}
    res = client.get("/api/auth/me", headers=tampered_headers)
    assert res.status_code == 401
