"""
Unit and integration tests for Google OR-Tools budget optimization engine.
Verifies binary knapsack formulation, multiple budget levels, strict budget ceiling enforcement,
prerequisite dependencies, and project eligibility constraints.
"""

import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from optimization.budget_optimizer import BudgetOptimizer, STANDARD_PROJECT_CATALOGUE

client = TestClient(app)


def test_ortools_optimizer_multiple_budgets():
    """Verifies that total selected cost strictly never exceeds the specified budget ceiling."""
    optimizer = BudgetOptimizer()
    test_budgets = [30.0, 50.0, 100.0, 150.0, 300.0, 500.0, 1000.0]

    for budget in test_budgets:
        res = optimizer.optimize(budget_lakhs=budget)

        assert res["solver_status"] in ["OPTIMAL", "FEASIBLE"], f"Failed on budget {budget}"
        assert res["total_cost"] <= budget, f"Cost {res['total_cost']} exceeded budget {budget}!"
        assert res["remaining_budget"] >= 0.0
        assert round(res["total_cost"] + res["remaining_budget"], 2) == round(budget, 2)
        assert res["selected_count"] == len(res["selected_projects"])
        assert res["rejected_count"] == len(res["rejected_projects"])


def test_ortools_eligibility_constraint():
    """Verifies that ineligible projects (is_eligible = False) are never selected."""
    optimizer = BudgetOptimizer()
    # Even with a very large budget, ineligible projects must not be chosen
    res = optimizer.optimize(budget_lakhs=2000.0)

    for p in res["selected_projects"]:
        assert p.get("is_eligible", True) is True, f"Ineligible project {p['id']} was selected!"

    # Verify that project 205 (which has is_eligible = False) is in rejected_projects
    rejected_ids = {p["id"] for p in res["rejected_projects"]}
    assert 205 in rejected_ids
    proj_205 = next(p for p in res["rejected_projects"] if p["id"] == 205)
    assert "ineligible" in proj_205.get("rejection_reason", "").lower()


def test_ortools_dependency_constraint():
    """
    Verifies that project dependencies are respected:
    Project 102 depends on Project 101.
    If 102 is selected, 101 must also be selected.
    """
    optimizer = BudgetOptimizer()

    # Test across various budgets
    for budget in [30.0, 50.0, 150.0, 400.0]:
        res = optimizer.optimize(budget_lakhs=budget, enforce_dependencies=True)
        selected_ids = {p["id"] for p in res["selected_projects"]}

        if 102 in selected_ids:
            assert 101 in selected_ids, "Project 102 was selected without prerequisite 101!"


def test_ortools_edge_cases_and_infeasibility():
    """Verifies handling of zero budget and negative budget inputs."""
    optimizer = BudgetOptimizer()

    # Budget = 0
    res_zero = optimizer.optimize(budget_lakhs=0.0)
    assert res_zero["total_cost"] == 0.0
    assert len(res_zero["selected_projects"]) == 0

    # Negative budget
    res_neg = optimizer.optimize(budget_lakhs=-50.0)
    assert res_neg["solver_status"] == "INFEASIBLE"
    assert len(res_neg["selected_projects"]) == 0


def test_api_optimization_run_endpoint():
    """Tests POST /api/optimization/run returns all required fields."""
    payload = {
        "total_budget_lakhs": 150.0,
        "taluka_filter": "All",
        "sector_weights": {
            "water": 0.30,
            "roads": 0.25,
            "sanitation": 0.20,
            "healthcare": 0.15,
            "education": 0.05,
            "electricity": 0.05,
        },
        "enforce_dependencies": True,
    }
    response = client.post("/api/optimization/run", json=payload)
    assert response.status_code == 200, response.text
    data = response.json()

    # Verify all user required return fields
    assert "selected_projects" in data
    assert "rejected_projects" in data
    assert "total_cost" in data
    assert "remaining_budget" in data
    assert "estimated_beneficiaries" in data
    assert "objective_value" in data
    assert "solver_status" in data

    assert data["solver_status"] in ["OPTIMAL", "FEASIBLE"]
    assert data["total_cost"] <= 150.0
    assert data["remaining_budget"] >= 0.0
    assert len(data["selected_projects"]) > 0


def test_api_optimization_catalogue_endpoint():
    """Tests GET /api/optimization/catalogue returns projects with required attributes."""
    response = client.get("/api/optimization/catalogue")
    assert response.status_code == 200, response.text
    data = response.json()

    assert "projects" in data
    assert len(data["projects"]) > 0

    first = data["projects"][0]
    required_keys = [
        "name", "village_name", "sector", "estimated_cost",
        "priority_score", "estimated_beneficiaries", "expected_impact", "is_eligible"
    ]
    for k in required_keys:
        assert k in first, f"Missing key {k} in project catalogue item"
