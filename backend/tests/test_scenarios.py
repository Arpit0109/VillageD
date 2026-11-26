import pytest
from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)


def test_run_scenario_optimization_baseline():
    """
    Test POST /api/scenarios/run with standard ₹50 Lakh budget.
    Verifies actual OR-Tools solver execution, financial constraints,
    beneficiaries, objective calculation, and assumption disclaimer.
    """
    payload = {
        "scenario_name": "Test ₹50 Lakh Scenario",
        "budget_lakhs": 50.0,
        "taluka_filter": "All",
        "save_to_db": True
    }
    response = client.post("/api/scenarios/run", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert data["scenario_id"] is not None
    assert data["budget_lakhs"] == 50.0
    assert data["total_cost"] <= 50.0
    assert abs((data["total_cost"] + data["remaining_budget"]) - 50.0) < 0.05
    assert data["estimated_beneficiaries"] > 0
    assert data["objective_value"] > 0.0
    assert data["selected_projects_count"] > 0
    assert data["solver_status"] in ["OPTIMAL", "FEASIBLE"]
    assert len(data["selected_projects"]) == data["selected_projects_count"]
    assert "assumption_disclaimer" in data
    assert "estimates" in data["assumption_disclaimer"].lower()


def test_project_parameter_modifications():
    """
    Test modifying project eligibility, cost, priority, and beneficiaries.
    Verify that an officer-marked ineligible project is excluded by OR-Tools.
    """
    # 1. First run without modification (Project 101: Besa Water Supply is normally eligible)
    res_base = client.post("/api/scenarios/run", json={"budget_lakhs": 50.0, "save_to_db": False})
    assert res_base.status_code == 200
    d_base = res_base.json()
    base_selected_ids = [p["id"] for p in d_base["selected_projects"]]

    # 2. Modify Project 101 to be explicitly ineligible
    mod_payload = {
        "scenario_name": "Ineligibility Constraint Test",
        "budget_lakhs": 50.0,
        "project_modifications": [
            {
                "id": 101,
                "is_eligible": False
            }
        ],
        "save_to_db": False
    }
    res_mod = client.post("/api/scenarios/run", json=mod_payload)
    assert res_mod.status_code == 200
    d_mod = res_mod.json()

    mod_selected_ids = [p["id"] for p in d_mod["selected_projects"]]
    assert 101 not in mod_selected_ids

    # Verify Project 101 appears in rejected_projects
    rejected_101 = [p for p in d_mod["rejected_projects"] if p["id"] == 101]
    assert len(rejected_101) == 1
    assert "ineligible" in rejected_101[0].get("rejection_reason", "").lower()


def test_modify_project_costs_and_beneficiaries():
    """Test modifying project costs and beneficiary estimates."""
    mod_payload = {
        "scenario_name": "Cost & Beneficiary Override Test",
        "budget_lakhs": 100.0,
        "project_modifications": [
            {
                "id": 103,
                "estimated_cost": 5.0,  # Lower cost
                "priority_score": 99.0,  # Boost priority
                "estimated_beneficiaries": 9999,
                "expected_impact": 95.0,
                "is_eligible": True
            }
        ],
        "save_to_db": False
    }
    response = client.post("/api/scenarios/run", json=mod_payload)
    assert response.status_code == 200
    data = response.json()

    # Project 103 must be selected with the updated values
    sel_103 = [p for p in data["selected_projects"] if p["id"] == 103]
    assert len(sel_103) == 1
    assert sel_103[0]["estimated_cost"] == 5.0
    assert sel_103[0]["priority_score"] == 99.0
    assert sel_103[0]["estimated_beneficiaries"] == 9999


def test_compare_canonical_scenarios():
    """
    Test GET /api/scenarios/compare/presets.
    Verifies that OR-Tools solves all 4 scenarios: ₹30L, ₹50L, ₹75L, and ₹1 Crore.
    """
    response = client.get("/api/scenarios/compare/presets")
    assert response.status_code == 200
    data = response.json()

    assert "scenarios" in data
    assert len(data["scenarios"]) == 4

    scenarios = data["scenarios"]
    s30 = next(s for s in scenarios if s["budget_lakhs"] == 30.0)
    s50 = next(s for s in scenarios if s["budget_lakhs"] == 50.0)
    s75 = next(s for s in scenarios if s["budget_lakhs"] == 75.0)
    s100 = next(s for s in scenarios if s["budget_lakhs"] == 100.0)

    # Budget ceilings respected
    assert s30["total_cost"] <= 30.0
    assert s50["total_cost"] <= 50.0
    assert s75["total_cost"] <= 75.0
    assert s100["total_cost"] <= 100.0

    # Monotonic scaling: higher budget yields equal or greater beneficiaries & projects
    assert s100["estimated_beneficiaries"] >= s50["estimated_beneficiaries"] >= s30["estimated_beneficiaries"]
    assert s100["selected_projects_count"] >= s50["selected_projects_count"] >= s30["selected_projects_count"]

    # Project selection matrix exists
    assert "project_selection_matrix" in data
    assert len(data["project_selection_matrix"]) > 0
    first_proj = data["project_selection_matrix"][0]
    assert "selected_at_30L" in first_proj
    assert "selected_at_50L" in first_proj
    assert "selected_at_75L" in first_proj
    assert "selected_at_100L" in first_proj


def test_list_scenarios_and_get_by_id():
    """Test GET /api/scenarios and GET /api/scenarios/{scenario_id}."""
    # 1. Run and save a distinct scenario
    payload = {
        "scenario_name": "Integration Test Saved Scenario",
        "description": "Persistence verification run",
        "budget_lakhs": 65.0,
        "save_to_db": True
    }
    create_res = client.post("/api/scenarios/run", json=payload)
    assert create_res.status_code == 200
    created = create_res.json()
    scenario_id = created["scenario_id"]
    assert scenario_id is not None

    # 2. Verify in list
    list_res = client.get("/api/scenarios")
    assert list_res.status_code == 200
    scenarios = list_res.json()
    assert any(s["scenario_id"] == scenario_id for s in scenarios)

    # 3. Verify single scenario detail
    get_res = client.get(f"/api/scenarios/{scenario_id}")
    assert get_res.status_code == 200
    detail = get_res.json()
    assert detail["scenario_id"] == scenario_id
    assert detail["scenario_name"] == "Integration Test Saved Scenario"
    assert detail["budget_lakhs"] == 65.0
    assert detail["total_cost"] <= 65.0
    assert len(detail["selected_projects"]) > 0


def test_scenario_not_found_404():
    """Test GET /api/scenarios/{scenario_id} returns 404 for non-existent scenario."""
    response = client.get("/api/scenarios/999999")
    assert response.status_code == 404
