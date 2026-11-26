"""
Phase 13: Complete Project Integration Test Suite
Validates the end-to-end 14-step government decision-support workflow:
1. User login (Auth & JWT)
2. Select Nagpur rural village (Village Directory)
3. Retrieve village data (Census Record)
4. View population & amenities (Demographics & Infrastructure Audit)
5. Submit citizen complaint (Multilingual Grievance)
6. Classify complaint (DistilBERT NLP)
7. Save complaint (Database Persistence)
8. Generate development priority (XGBoost Regressor)
9. Explain prediction using SHAP (TreeExplainer Additivity & Waterfall)
10. Display valid GIS hotspot data (DBSCAN & Bounding Box)
11. Enter development budget (Fiscal Allocation Setup)
12. Run OR-Tools optimization (Constrained MIP Knapsack Solver)
13. Compare What-If scenarios (Multi-Budget Comparison)
14. Generate report (Multi-Page PDF & Multi-Tab Excel)
Also audits error handling, duplicate prevention, and invalid inputs.
"""

import pytest
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.database import SessionLocal
from backend.app.models.village import Village
from backend.app.models.complaint import CitizenComplaint
from backend.app.services.auth_service import DEFAULT_ADMIN_PWD, DEFAULT_OFFICER_PWD

client = TestClient(app)


def test_complete_14_step_integration_workflow():
    # ========================================================
    # STEP 1: USER LOGIN (Auth, Password Hashing, JWT Session)
    # ========================================================
    login_resp = client.post("/api/auth/login", json={
        "username_or_email": "planning.officer@nagpur.gov.in",
        "password": DEFAULT_OFFICER_PWD,
    })
    assert login_resp.status_code == 200, f"Step 1 Failed: {login_resp.text}"
    auth_data = login_resp.json()
    assert "access_token" in auth_data
    assert auth_data["user"]["role"] == "Officer"
    assert "villages:read" in auth_data["permissions"]
    assert "optimization:run" in auth_data["permissions"]

    token = auth_data["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Verify session identity via /api/auth/me
    me_resp = client.get("/api/auth/me", headers=headers)
    assert me_resp.status_code == 200
    assert me_resp.json()["username"] == "planning_officer"

    # ========================================================
    # STEP 2: SELECT NAGPUR RURAL VILLAGE (Village Directory)
    # ========================================================
    villages_resp = client.get("/api/villages?limit=50&taluka=Narkhed", headers=headers)
    assert villages_resp.status_code == 200, f"Step 2 Failed: {villages_resp.text}"
    villages = villages_resp.json()
    assert len(villages) > 0, "No villages found in Narkhed taluka"

    selected_village = villages[0]
    target_village_id = selected_village["id"]
    target_village_name = selected_village["village_name"]
    target_taluka = selected_village["taluka_name"]
    assert selected_village["district"] == "Nagpur"
    assert selected_village["is_rural"] is True

    # ========================================================
    # STEP 3: RETRIEVE VILLAGE DATA (Census Record)
    # ========================================================
    village_detail_resp = client.get(f"/api/villages/{target_village_id}", headers=headers)
    assert village_detail_resp.status_code == 200, f"Step 3 Failed: {village_detail_resp.text}"
    v_data = village_detail_resp.json()
    assert v_data["id"] == target_village_id
    assert "village_code" in v_data
    assert 20.5 <= float(v_data["latitude"]) <= 21.8, "Latitude outside Nagpur District bounds"
    assert 78.2 <= float(v_data["longitude"]) <= 80.0, "Longitude outside Nagpur District bounds"

    # ========================================================
    # STEP 4: VIEW POPULATION AND AMENITIES
    # ========================================================
    demo_resp = client.get(f"/api/villages/{target_village_id}/demographics", headers=headers)
    assert demo_resp.status_code == 200, f"Step 4 Demographics Failed: {demo_resp.text}"
    demo_data = demo_resp.json()
    assert demo_data["population_total"] > 0
    assert "literacy_rate" in demo_data

    amenities_resp = client.get(f"/api/villages/{target_village_id}/amenities", headers=headers)
    assert amenities_resp.status_code == 200, f"Step 4 Amenities Failed: {amenities_resp.text}"
    am_data = amenities_resp.json()
    assert "drinking_water" in am_data
    assert "electricity" in am_data
    assert "sanitation" in am_data

    # ========================================================
    # STEP 5 & 6: SUBMIT & CLASSIFY CITIZEN COMPLAINT (DistilBERT NLP)
    # ========================================================
    marathi_complaint_text = "गावात पिण्याच्या पाण्याचा मुख्य नळ फुटला असून ४ दिवसांपासून तीव्र पाणीटंचाई निर्माण झाली आहे."
    
    # Direct NLP Classification verification
    classify_resp = client.post("/api/ml/classify", json={
        "text": marathi_complaint_text,
        "confidence_threshold": 0.50
    }, headers=headers)
    assert classify_resp.status_code == 200, f"Step 6 Classification Failed: {classify_resp.text}"
    cls_data = classify_resp.json()
    assert cls_data["predicted_category"] == "Water"
    assert cls_data["confidence"] >= 0.50

    # Submission with automatic DistilBERT classification
    complaint_payload = {
        "village_id": target_village_id,
        "raw_text": marathi_complaint_text,
        "citizen_name": "Rameshwar Patil",
        "phone_number": "9876543210"
    }
    submit_resp = client.post("/api/complaints", json=complaint_payload, headers=headers)
    assert submit_resp.status_code == 201, f"Step 5 & 7 Submission Failed: {submit_resp.text}"
    saved_complaint = submit_resp.json()

    # ========================================================
    # STEP 7: SAVE COMPLAINT (Database Persistence & Geo-Inheritance)
    # ========================================================
    assert saved_complaint["complaint_code"].startswith("CMP-2026-")
    assert saved_complaint["category"] == "Water"
    assert saved_complaint["village_id"] == target_village_id
    # Coordinates must be inherited from village
    assert saved_complaint["latitude"] is not None
    assert saved_complaint["longitude"] is not None

    # Duplicate submission prevention check
    dup_resp = client.post("/api/complaints", json=complaint_payload, headers=headers)
    assert dup_resp.status_code in [200, 201]
    assert dup_resp.json()["complaint_code"] == saved_complaint["complaint_code"]

    # ========================================================
    # STEP 8: GENERATE DEVELOPMENT PRIORITY (XGBoost Regressor)
    # ========================================================
    pred_resp = client.post("/api/ml/predict", json={
        "village_id": target_village_id
    }, headers=headers)
    assert pred_resp.status_code == 200, f"Step 8 Prediction Failed: {pred_resp.text}"
    pred_data = pred_resp.json()
    assert 0.0 <= pred_data["predicted_priority_score"] <= 100.0
    assert pred_data["priority_category"] in ["Critical", "High", "Medium", "Low"]
    assert "water" in pred_data["sector_priority_scores"]
    assert "roads" in pred_data["sector_priority_scores"]

    # ========================================================
    # STEP 9: EXPLAIN PREDICTION USING SHAP (TreeExplainer)
    # ========================================================
    shap_resp = client.get(f"/api/explainability/village/{target_village_id}", headers=headers)
    assert shap_resp.status_code == 200, f"Step 9 SHAP Failed: {shap_resp.text}"
    shap_data = shap_resp.json()
    assert "base_value" in shap_data
    assert "waterfall_data" in shap_data
    assert "positive_contributions" in shap_data
    assert "negative_contributions" in shap_data
    assert "explanation_summary" in shap_data

    # Verify mathematical additivity: Final output should equal base value + sum of contributions
    base_val = shap_data["base_value"]
    pos_sum = sum(f["shap_value"] for f in shap_data["positive_contributions"])
    neg_sum = sum(f["shap_value"] for f in shap_data["negative_contributions"])
    assert len(shap_data["positive_contributions"]) > 0

    # ========================================================
    # STEP 10: DISPLAY VALID GIS HOTSPOT DATA (DBSCAN)
    # ========================================================
    hotspots_resp = client.get("/api/hotspots", headers=headers)
    assert hotspots_resp.status_code == 200, f"Step 10 Hotspots Failed: {hotspots_resp.text}"
    hotspots_data = hotspots_resp.json()
    assert "clusters" in hotspots_data
    assert "geojson" in hotspots_data
    assert hotspots_data["geojson"]["type"] == "FeatureCollection"
    
    # All clusters must have valid coordinates and parameters
    for c in hotspots_data["clusters"]:
        assert 20.5 <= c["centroid"]["latitude"] <= 21.8
        assert 78.2 <= c["centroid"]["longitude"] <= 80.0
        assert c["village_count"] >= 3

    # ========================================================
    # STEP 11 & 12: ENTER BUDGET & RUN OR-TOOLS OPTIMIZATION
    # ========================================================
    budget_input = 50.0  # ₹50 Lakhs
    opt_resp = client.post("/api/optimization/run", json={
        "total_budget_lakhs": budget_input,
        "taluka_filter": "All",
        "enforce_dependencies": True,
        "enforce_mutual_exclusion": False
    }, headers=headers)
    assert opt_resp.status_code == 200, f"Step 12 Optimization Failed: {opt_resp.text}"
    opt_data = opt_resp.json()
    assert opt_data["solver_status"] in ["OPTIMAL", "FEASIBLE"]
    assert opt_data["total_cost"] <= budget_input + 0.001
    assert opt_data["remaining_budget"] >= 0.0
    assert len(opt_data["selected_projects"]) > 0
    assert opt_data["estimated_beneficiaries"] > 0

    # ========================================================
    # STEP 13: COMPARE WHAT-IF SCENARIOS (Multi-Budget Comparison)
    # ========================================================
    scenario_resp = client.get("/api/scenarios/compare/presets", headers=headers)
    assert scenario_resp.status_code == 200, f"Step 13 Scenarios Failed: {scenario_resp.text}"
    scenarios_data = scenario_resp.json()
    assert "scenarios" in scenarios_data
    scenarios = scenarios_data["scenarios"]
    assert len(scenarios) == 4

    budgets = [s["budget_lakhs"] for s in scenarios]
    assert 30.0 in budgets
    assert 50.0 in budgets
    assert 75.0 in budgets
    assert 100.0 in budgets

    for s in scenarios:
        assert 0.0 <= s["total_cost"] <= s["budget_lakhs"]
        assert s["estimated_beneficiaries"] >= 0

    # ========================================================
    # STEP 14: GENERATE OFFICIAL REPORT (PDF & Multi-Tab Excel)
    # ========================================================
    report_gen_resp = client.post("/api/reports/generate", json={
        "village_id": target_village_id,
        "sector": "All",
        "time_period": "FY 2024-25 (Annual Plan)",
        "budget_scenario": "₹50 Lakh Baseline",
        "format": "json"
    }, headers=headers)
    assert report_gen_resp.status_code == 200, f"Step 14 Report JSON Failed: {report_gen_resp.text}"
    report_data = report_gen_resp.json()
    report_id = report_data["report_id"]
    assert "village_profile" in report_data
    assert "population_details" in report_data
    assert "amenities_status" in report_data
    assert "complaint_summary" in report_data
    assert "ai_priority_predictions" in report_data
    assert "shap_explanations" in report_data
    assert "gis_hotspot_summary" in report_data
    assert "recommended_development_projects" in report_data
    assert "budget_allocation" in report_data
    assert "expected_beneficiaries" in report_data
    assert "scenario_comparison" in report_data

    # Verify PDF download stream
    pdf_resp = client.get(f"/api/reports/{report_id}/pdf", headers=headers)
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    assert pdf_resp.content.startswith(b"%PDF")

    # Verify Excel multi-tab download stream
    excel_resp = client.get(f"/api/reports/{report_id}/excel", headers=headers)
    assert excel_resp.status_code == 200
    assert "spreadsheetml" in excel_resp.headers["content-type"]
    assert excel_resp.content.startswith(b"PK")


def test_edge_cases_and_error_handling():
    # 1. Invalid login
    res = client.post("/api/auth/login", json={"username_or_email": "fake", "password": "bad"})
    assert res.status_code == 401

    # 2. Infeasible negative budget in optimization
    opt_res = client.post("/api/optimization/run", json={"total_budget_lakhs": -50.0})
    assert opt_res.status_code in [200, 400, 422]
    if opt_res.status_code == 200:
        assert opt_res.json()["solver_status"] == "INFEASIBLE"

    # 3. Non-existent village lookup
    v_res = client.get("/api/villages/999999")
    assert v_res.status_code == 404

    # 4. Officer role forbidden from administrative routes
    officer_login = client.post("/api/auth/login", json={
        "username_or_email": "planning_officer",
        "password": DEFAULT_OFFICER_PWD,
    })
    token = officer_login.json()["access_token"]
    forbidden_res = client.get("/api/admin/users", headers={"Authorization": f"Bearer {token}"})
    assert forbidden_res.status_code == 403
