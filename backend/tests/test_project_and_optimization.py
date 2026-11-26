import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.app.main import app
from backend.app.database import SessionLocal
from backend.app.models.project import Project
from backend.app.models.village import Village

client = TestClient(app)


# Case 1: Create a new project
def test_01_create_new_project():
    payload = {
        "title": "Besa Solar Deep Tubewell Installation",
        "description": "Installation of 5HP solar powered submersible pump with 10,000L overhead storage.",
        "village_id": 1,
        "sector": "Water",
        "estimated_cost": 1850000.0,
        "beneficiaries_count": 1250,
        "priority": 4,
        "expected_impact": 88.0,
        "duration_months": 8,
        "status": "Proposed",
        "is_eligible": True,
    }
    res = client.post("/api/projects", json=payload)
    assert res.status_code == 201, res.text
    data = res.json()
    assert data["title"] == payload["title"]
    assert data["sector"] == "Water"
    assert data["estimated_cost"] == 1850000.0
    assert data["priority"] == 4
    assert data["expected_impact"] == 88.0
    assert data["duration_months"] == 8
    assert data["is_eligible"] is True
    assert "PRJ-NGP-" in data["project_code"]
    assert data["id"] > 0
    return data["id"]


# Case 2: Edit project details
def test_02_edit_project_details():
    # First create
    p_id = test_01_create_new_project()

    update_payload = {
        "title": "Besa Solar Deep Tubewell Scheme (Phase 2 Expanded)",
        "estimated_cost": 2200000.0,
        "priority": 5,
        "expected_impact": 95.0,
        "duration_months": 12,
        "status": "Approved"
    }
    res = client.put(f"/api/projects/{p_id}", json=update_payload)
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["title"] == "Besa Solar Deep Tubewell Scheme (Phase 2 Expanded)"
    assert data["estimated_cost"] == 2200000.0
    assert data["priority"] == 5
    assert data["expected_impact"] == 95.0
    assert data["duration_months"] == 12
    assert data["status"] == "Approved"


# Case 3: Delete a project
def test_03_delete_project():
    # Create project to delete
    p_id = test_01_create_new_project()

    res = client.delete(f"/api/projects/{p_id}")
    assert res.status_code == 200, res.text
    assert res.json()["success"] is True

    # Subsequent GET should return 404
    get_res = client.get(f"/api/projects/{p_id}")
    assert get_res.status_code == 404


# Case 4: Verify database persistence
def test_04_verify_database_persistence():
    payload = {
        "title": "Direct Database Persistence Verification Scheme",
        "village_id": 2,
        "sector": "Roads",
        "estimated_cost": 3500000.0,
        "beneficiaries_count": 2400,
        "priority": 5,
        "expected_impact": 90.0,
        "duration_months": 10,
        "status": "Approved",
        "is_eligible": True,
    }
    res = client.post("/api/projects", json=payload)
    assert res.status_code == 201
    created_id = res.json()["id"]

    # Open a fresh database session and query directly
    db: Session = SessionLocal()
    try:
        db_p = db.query(Project).filter(Project.id == created_id).first()
        assert db_p is not None
        assert db_p.title == payload["title"]
        assert db_p.estimated_cost == 3500000.0
        assert db_p.priority == 5
        assert db_p.is_eligible is True
    finally:
        db.close()


# Case 5: Run optimization with sufficient budget
def test_05_run_optimization_sufficient_budget():
    payload = {
        "available_budget": 20000000.0,  # ₹2 Crore (200 Lakhs)
        "taluka_filter": "All",
        "sector_filter": "All",
    }
    res = client.post("/api/optimization/run", json=payload)
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["solver_status"] in ["OPTIMAL", "FEASIBLE"]
    assert data["total_selected_projects"] > 0
    assert data["total_allocated_budget"] <= 20000000.0
    assert data["remaining_budget"] >= 0.0
    assert data["total_expected_beneficiaries"] > 0
    assert data["total_estimated_benefit"] > 0.0


# Case 6: Run optimization with limited budget
def test_06_run_optimization_limited_budget():
    budget = 2500000.0  # ₹25 Lakhs
    payload = {
        "available_budget": budget,
        "taluka_filter": "All",
        "sector_filter": "All",
    }
    res = client.post("/api/optimization/run", json=payload)
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["solver_status"] in ["OPTIMAL", "FEASIBLE"]
    assert data["total_allocated_budget"] <= budget
    assert len(data["rejected_projects"]) > 0
    # Verify rejected projects have specific meaningful rejection reasons
    for r in data["rejected_projects"]:
        assert "rejection_reason" in r
        assert len(r["rejection_reason"]) > 5


# Case 7: Run optimization with zero budget
def test_07_run_optimization_zero_budget():
    payload = {
        "available_budget": 0.0,
        "taluka_filter": "All",
    }
    res = client.post("/api/optimization/run", json=payload)
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["total_selected_projects"] == 0
    assert data["total_allocated_budget"] == 0.0
    assert data["remaining_budget"] == 0.0
    assert len(data["rejected_projects"]) > 0
    assert "Zero available budget" in data["rejected_projects"][0]["rejection_reason"]


# Case 8: Test invalid budget inputs
def test_08_invalid_budget_inputs():
    # Negative budget should be rejected by validation
    payload = {
        "available_budget": -500000.0,
    }
    res = client.post("/api/optimization/run", json=payload)
    assert res.status_code in [400, 422]


# Case 9: Test when no eligible projects exist
def test_09_no_eligible_projects():
    # Extremely high minimum priority that no project can satisfy
    payload = {
        "available_budget": 10000000.0,
        "min_priority": 99.0,
        "sector_filter": "Education",
    }
    res = client.post("/api/optimization/run", json=payload)
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["total_selected_projects"] == 0
    for r in data["rejected_projects"]:
        assert "Priority" in r["rejection_reason"] or "budget" in r["rejection_reason"].lower() or "candidate" in r["rejection_reason"].lower()


# Case 10: Test projects with different priorities
def test_10_projects_with_different_priorities():
    custom_projects = [
        {
            "id": 901,
            "name": "Low Priority Park",
            "village_id": 1,
            "village_name": "Besa",
            "taluka": "Nagpur Rural",
            "sector": "Education",
            "estimated_cost": 10.0,
            "priority_score": 20.0,
            "priority": 1,
            "estimated_beneficiaries": 200,
            "expected_impact": 30.0,
            "is_eligible": True,
        },
        {
            "id": 902,
            "name": "Critical Clean Water Supply",
            "village_id": 1,
            "village_name": "Besa",
            "taluka": "Nagpur Rural",
            "sector": "Water",
            "estimated_cost": 10.0,
            "priority_score": 95.0,
            "priority": 5,
            "estimated_beneficiaries": 5000,
            "expected_impact": 95.0,
            "is_eligible": True,
        }
    ]
    # Budget only enough for 1 project (₹10 Lakhs)
    payload = {
        "available_budget": 1000000.0,  # ₹10 Lakhs
        "projects": custom_projects,
    }
    res = client.post("/api/optimization/run", json=payload)
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["total_selected_projects"] == 1
    # Critical project must be chosen over low priority project
    assert data["selected_projects"][0]["id"] == 902


# Case 11: Test maximum project count constraint
def test_11_maximum_project_count():
    payload = {
        "available_budget": 15000000.0,  # ₹1.5 Crore (plenty of budget for 5+ projects)
        "max_projects": 2,
    }
    res = client.post("/api/optimization/run", json=payload)
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["total_selected_projects"] <= 2


# Case 12: Test project eligibility constraint
def test_12_project_eligibility():
    custom_projects = [
        {
            "id": 903,
            "name": "Ineligible Project (Clearance Blocked)",
            "village_id": 1,
            "village_name": "Besa",
            "taluka": "Nagpur Rural",
            "sector": "Roads",
            "estimated_cost": 5.0,
            "priority_score": 99.0,
            "priority": 5,
            "estimated_beneficiaries": 10000,
            "expected_impact": 99.0,
            "is_eligible": False,  # Flagged ineligible
        },
        {
            "id": 904,
            "name": "Eligible Normal Project",
            "village_id": 1,
            "village_name": "Besa",
            "taluka": "Nagpur Rural",
            "sector": "Water",
            "estimated_cost": 5.0,
            "priority_score": 60.0,
            "priority": 3,
            "estimated_beneficiaries": 1000,
            "expected_impact": 70.0,
            "is_eligible": True,
        }
    ]
    payload = {
        "available_budget": 1000000.0,  # ₹10 Lakhs (can afford both)
        "projects": custom_projects,
    }
    res = client.post("/api/optimization/run", json=payload)
    assert res.status_code == 200, res.text
    data = res.json()
    selected_ids = [p["id"] for p in data["selected_projects"]]
    assert 903 not in selected_ids
    assert 904 in selected_ids
    # Verify ineligible reason
    rejected_reasons = {r["id"]: r["rejection_reason"] for r in data["rejected_projects"]}
    assert "ineligible" in rejected_reasons[903].lower() or "clearance" in rejected_reasons[903].lower()


# Case 13: Compare three different budget scenarios
def test_13_compare_three_different_budget_scenarios():
    payload = {
        "budgets": [3000000.0, 5000000.0, 10000000.0],  # ₹30L, ₹50L, ₹1Cr
        "taluka": "All",
        "save_to_db": True,
    }
    res = client.post("/api/scenarios/compare", json=payload)
    assert res.status_code == 200, res.text
    data = res.json()
    scenarios = data["scenarios"]
    assert len(scenarios) == 3

    # Verify budgets and progressive allocations
    cost_30l = scenarios[0]["total_cost"]
    cost_50l = scenarios[1]["total_cost"]
    cost_100l = scenarios[2]["total_cost"]

    assert cost_30l <= 30.0
    assert cost_50l <= 50.0
    assert cost_100l <= 100.0
    assert cost_100l >= cost_50l >= cost_30l


# Case 14: Verify selected project costs never exceed the available budget
def test_14_verify_selected_costs_never_exceed_budget():
    test_budgets = [1500000.0, 4200000.0, 7800000.0, 12500000.0]
    for b in test_budgets:
        res = client.post("/api/optimization/run", json={"available_budget": b})
        assert res.status_code == 200
        data = res.json()
        assert data["total_allocated_budget"] <= b + 0.01
        assert data["remaining_budget"] >= -0.01


# Case 15: Verify frontend and backend integration (Statistics & Status Updates)
def test_15_project_statistics_and_status_patch():
    # 1. Check statistics endpoint
    stats_res = client.get("/api/projects/statistics")
    assert stats_res.status_code == 200
    stats = stats_res.json()
    assert "total_projects" in stats
    assert "proposed_projects" in stats
    assert "approved_projects" in stats
    assert "total_estimated_cost" in stats
    assert "total_expected_beneficiaries" in stats
    assert "sector_distribution" in stats
    assert stats["total_projects"] > 0

    # 2. Check status PATCH
    p_id = test_01_create_new_project()
    patch_res = client.patch(f"/api/projects/{p_id}/status", json={"status": "In Progress"})
    assert patch_res.status_code == 200
    assert patch_res.json()["status"] == "In Progress"

    # Verify persistence of status
    get_res = client.get(f"/api/projects/{p_id}")
    assert get_res.status_code == 200
    assert get_res.json()["status"] == "In Progress"
