"""
Google OR-Tools Budget Optimization Engine
Nagpur District Rural Development Decision-Support System

Module: optimization/budget_optimizer.py
Description:
Binary Integer Linear Programming (0-1 Knapsack / MIP) budget allocation solver
using Google OR-Tools (SCIP / CBC solver).

Maximizes total social development benefit across rural villages of Nagpur District
subject to fiscal ceiling, project eligibility, mutual exclusion, and prerequisite dependencies.
"""

import time
import math
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from typing import Dict, List, Any, Optional, Tuple
from ortools.linear_solver import pywraplp

from optimization.objective import (
    compute_project_benefit,
    compute_benefit_cost_ratio,
    DEFAULT_SECTOR_WEIGHTS,
    DEFAULT_OBJECTIVE_WEIGHTS,
)
from optimization.constraints import OptimizationConstraintsManager

# Official 13 Rural Talukas of Nagpur District
NAGPUR_TALUKAS = [
    "Nagpur Rural",
    "Hingna",
    "Kamptee",
    "Katol",
    "Narkhed",
    "Savner",
    "Kalameshwar",
    "Ramtek",
    "Mauda",
    "Parseoni",
    "Umred",
    "Kuhi",
    "Bhiwapur",
]

# Standard baseline project catalogue for Nagpur Rural District
STANDARD_PROJECT_CATALOGUE: List[Dict[str, Any]] = [
    # 1. Drinking Water
    {
        "id": 101,
        "name": "Besa Solar-Powered Piped Water Supply Scheme",
        "village_id": 1,
        "village_name": "Besa",
        "taluka": "Nagpur Rural",
        "sector": "Water",
        "estimated_cost": 28.5,
        "priority_score": 78.4,
        "estimated_beneficiaries": 3420,
        "expected_impact": 88.0,
        "is_eligible": True,
        "dependencies": [],
    },
    {
        "id": 102,
        "name": "Besa Water Treatment & RO Filtration Plant",
        "village_id": 1,
        "village_name": "Besa",
        "taluka": "Nagpur Rural",
        "sector": "Water",
        "estimated_cost": 16.0,
        "priority_score": 75.0,
        "estimated_beneficiaries": 3420,
        "expected_impact": 82.0,
        "is_eligible": True,
        "dependencies": [101],  # Depends on Piped Water Network (101)
    },
    {
        "id": 103,
        "name": "Wadi Community Borewell & Storage Tank",
        "village_id": 2,
        "village_name": "Wadi",
        "taluka": "Nagpur Rural",
        "sector": "Water",
        "estimated_cost": 14.5,
        "priority_score": 64.2,
        "estimated_beneficiaries": 2850,
        "expected_impact": 72.0,
        "is_eligible": True,
        "dependencies": [],
    },
    {
        "id": 104,
        "name": "Gumgaon Rural Water Supply Modernization",
        "village_id": 3,
        "village_name": "Gumgaon",
        "taluka": "Hingna",
        "sector": "Water",
        "estimated_cost": 22.0,
        "priority_score": 69.5,
        "estimated_beneficiaries": 2100,
        "expected_impact": 80.0,
        "is_eligible": True,
        "dependencies": [],
    },
    {
        "id": 105,
        "name": "Parseoni Jal Jeevan Piped Tap Connectivity",
        "village_id": 10,
        "village_name": "Parseoni",
        "taluka": "Parseoni",
        "sector": "Water",
        "estimated_cost": 34.0,
        "priority_score": 84.1,
        "estimated_beneficiaries": 4800,
        "expected_impact": 92.0,
        "is_eligible": True,
        "dependencies": [],
    },
    {
        "id": 106,
        "name": "Bhiwapur Deep Aquifer Exploration & Overhead Tank",
        "village_id": 13,
        "village_name": "Bhiwapur",
        "taluka": "Bhiwapur",
        "sector": "Water",
        "estimated_cost": 26.5,
        "priority_score": 86.8,
        "estimated_beneficiaries": 3600,
        "expected_impact": 89.0,
        "is_eligible": True,
        "dependencies": [],
    },
    # 2. Roads & Connectivity
    {
        "id": 201,
        "name": "Katol to Ambada PMGSY Pucca Road & Culvert",
        "village_id": 4,
        "village_name": "Ambada",
        "taluka": "Katol",
        "sector": "Roads",
        "estimated_cost": 42.0,
        "priority_score": 82.5,
        "estimated_beneficiaries": 4150,
        "expected_impact": 86.0,
        "is_eligible": True,
        "dependencies": [],
    },
    {
        "id": 202,
        "name": "Narkhed Rural All-Weather Road Asphalt Overlay",
        "village_id": 5,
        "village_name": "Narkhed Rural",
        "taluka": "Narkhed",
        "sector": "Roads",
        "estimated_cost": 36.5,
        "priority_score": 73.0,
        "estimated_beneficiaries": 3200,
        "expected_impact": 78.0,
        "is_eligible": True,
        "dependencies": [],
    },
    {
        "id": 203,
        "name": "Savner Agricultural Market Link Road",
        "village_id": 6,
        "village_name": "Savner Rural",
        "taluka": "Savner",
        "sector": "Roads",
        "estimated_cost": 29.0,
        "priority_score": 68.4,
        "estimated_beneficiaries": 2900,
        "expected_impact": 75.0,
        "is_eligible": True,
        "dependencies": [],
    },
    {
        "id": 204,
        "name": "Kuhi River Bridge & Approach Road",
        "village_id": 12,
        "village_name": "Kuhi",
        "taluka": "Kuhi",
        "sector": "Roads",
        "estimated_cost": 55.0,
        "priority_score": 88.0,
        "estimated_beneficiaries": 5100,
        "expected_impact": 94.0,
        "is_eligible": True,
        "dependencies": [],
    },
    {
        "id": 205,
        "name": "Umred Forest Border Road Paving (Pending Clearance)",
        "village_id": 11,
        "village_name": "Umred Rural",
        "taluka": "Umred",
        "sector": "Roads",
        "estimated_cost": 48.0,
        "priority_score": 91.0,
        "estimated_beneficiaries": 1800,
        "expected_impact": 85.0,
        "is_eligible": False,  # Ineligible demonstration constraint
        "dependencies": [],
    },
    # 3. Healthcare Infrastructure
    {
        "id": 301,
        "name": "Kalameshwar Primary Health Sub-Centre Construction",
        "village_id": 7,
        "village_name": "Kalameshwar Rural",
        "taluka": "Kalameshwar",
        "sector": "Healthcare",
        "estimated_cost": 24.0,
        "priority_score": 81.2,
        "estimated_beneficiaries": 3800,
        "expected_impact": 90.0,
        "is_eligible": True,
        "dependencies": [],
    },
    {
        "id": 302,
        "name": "Ramtek Tribal Mobile Medical Clinic & Diagnostic Unit",
        "village_id": 8,
        "village_name": "Ramtek Rural",
        "taluka": "Ramtek",
        "sector": "Healthcare",
        "estimated_cost": 18.5,
        "priority_score": 87.5,
        "estimated_beneficiaries": 4200,
        "expected_impact": 88.0,
        "is_eligible": True,
        "dependencies": [],
    },
    {
        "id": 303,
        "name": "Mauda Health Sub-Centre Solarization & Cold Chain",
        "village_id": 9,
        "village_name": "Mauda Rural",
        "taluka": "Mauda",
        "sector": "Healthcare",
        "estimated_cost": 12.0,
        "priority_score": 67.0,
        "estimated_beneficiaries": 2400,
        "expected_impact": 76.0,
        "is_eligible": True,
        "dependencies": [],
    },
    {
        "id": 304,
        "name": "Bhiwapur 24x7 Emergency Medical Response Unit",
        "village_id": 13,
        "village_name": "Bhiwapur",
        "taluka": "Bhiwapur",
        "sector": "Healthcare",
        "estimated_cost": 31.0,
        "priority_score": 85.4,
        "estimated_beneficiaries": 4500,
        "expected_impact": 91.0,
        "is_eligible": True,
        "dependencies": [],
    },
    # 4. Education & Skill
    {
        "id": 401,
        "name": "Hingna ZP Primary School Digital Smart Classrooms",
        "village_id": 3,
        "village_name": "Gumgaon",
        "taluka": "Hingna",
        "sector": "Education",
        "estimated_cost": 11.5,
        "priority_score": 62.0,
        "estimated_beneficiaries": 650,
        "expected_impact": 74.0,
        "is_eligible": True,
        "dependencies": [],
    },
    {
        "id": 402,
        "name": "Parseoni ZP High School Science Laboratory & Library",
        "village_id": 10,
        "village_name": "Parseoni",
        "taluka": "Parseoni",
        "sector": "Education",
        "estimated_cost": 15.0,
        "priority_score": 79.5,
        "estimated_beneficiaries": 1100,
        "expected_impact": 84.0,
        "is_eligible": True,
        "dependencies": [],
    },
    {
        "id": 403,
        "name": "Ramtek Tribal Residential School Building Expansion",
        "village_id": 8,
        "village_name": "Ramtek Rural",
        "taluka": "Ramtek",
        "sector": "Education",
        "estimated_cost": 32.0,
        "priority_score": 84.0,
        "estimated_beneficiaries": 1400,
        "expected_impact": 86.0,
        "is_eligible": True,
        "dependencies": [],
    },
    # 5. Sanitation & Drainage
    {
        "id": 501,
        "name": "Besa Underground Concrete Drainage Network",
        "village_id": 1,
        "village_name": "Besa",
        "taluka": "Nagpur Rural",
        "sector": "Sanitation",
        "estimated_cost": 38.0,
        "priority_score": 86.2,
        "estimated_beneficiaries": 3420,
        "expected_impact": 92.0,
        "is_eligible": True,
        "dependencies": [],
    },
    {
        "id": 502,
        "name": "Kamptee Rural Community Solid Waste Segregation Plant",
        "village_id": 14,
        "village_name": "Kamptee Rural",
        "taluka": "Kamptee",
        "sector": "Sanitation",
        "estimated_cost": 19.0,
        "priority_score": 71.0,
        "estimated_beneficiaries": 2900,
        "expected_impact": 79.0,
        "is_eligible": True,
        "dependencies": [],
    },
    {
        "id": 503,
        "name": "Kuhi Community Bio-Toilets & Septic Maintenance",
        "village_id": 12,
        "village_name": "Kuhi",
        "taluka": "Kuhi",
        "sector": "Sanitation",
        "estimated_cost": 14.0,
        "priority_score": 80.5,
        "estimated_beneficiaries": 2600,
        "expected_impact": 81.0,
        "is_eligible": True,
        "dependencies": [],
    },
    # 6. Electricity & Power
    {
        "id": 601,
        "name": "Katol Dedicated Agricultural Solar Feeder (MSKVY)",
        "village_id": 4,
        "village_name": "Ambada",
        "taluka": "Katol",
        "sector": "Electricity",
        "estimated_cost": 27.5,
        "priority_score": 76.8,
        "estimated_beneficiaries": 1850,
        "expected_impact": 85.0,
        "is_eligible": True,
        "dependencies": [],
    },
    {
        "id": 602,
        "name": "Narkhed Village Solar Microgrid & Streetlight Grid",
        "village_id": 5,
        "village_name": "Narkhed Rural",
        "taluka": "Narkhed",
        "sector": "Electricity",
        "estimated_cost": 17.0,
        "priority_score": 65.4,
        "estimated_beneficiaries": 2100,
        "expected_impact": 77.0,
        "is_eligible": True,
        "dependencies": [],
    },
    {
        "id": 603,
        "name": "Bhiwapur Agricultural Feeder Solarization",
        "village_id": 13,
        "village_name": "Bhiwapur",
        "taluka": "Bhiwapur",
        "sector": "Electricity",
        "estimated_cost": 21.0,
        "priority_score": 79.0,
        "estimated_beneficiaries": 2300,
        "expected_impact": 82.0,
        "is_eligible": True,
        "dependencies": [],
    },
]


class BudgetOptimizer:
    """
    Solves the constrained multi-sector binary project selection problem
    using Google OR-Tools MIP solver.
    """

    def __init__(self, solver_name: str = "SCIP"):
        self.solver_name = solver_name

    def get_catalogue(
        self,
        taluka_filter: Optional[str] = None,
        sector_filter: Optional[str] = None,
        db=None,
    ) -> List[Dict[str, Any]]:
        """Returns filtered project catalogue."""
        if db is not None:
            # Import lazily to avoid the service -> catalogue circular import.
            from backend.app.services.ortools_service import ortools_optimizer

            return ortools_optimizer.load_candidate_projects_from_db(
                db=db,
                taluka_filter=taluka_filter,
                sector_filter=sector_filter,
            )

        items = list(STANDARD_PROJECT_CATALOGUE)

        if taluka_filter and taluka_filter != "All":
            clean_taluka = "Nagpur Rural" if "nagpur" in taluka_filter.lower() else taluka_filter
            items = [p for p in items if p["taluka"].lower() == clean_taluka.lower()]

        if sector_filter and sector_filter != "All":
            items = [p for p in items if p["sector"].lower() == sector_filter.lower()]

        return items

    def optimize(
        self,
        budget_lakhs: float,
        projects: Optional[List[Dict[str, Any]]] = None,
        sector_weights: Optional[Dict[str, float]] = None,
        objective_weights: Optional[Dict[str, float]] = None,
        taluka_filter: Optional[str] = None,
        enforce_dependencies: bool = True,
        enforce_mutual_exclusion: bool = False,
    ) -> Dict[str, Any]:
        """
        Executes Google OR-Tools optimization.

        Parameters:
            budget_lakhs: Maximum available budget ceiling in Lakhs INR.
            projects: Optional custom list of candidate projects.
            sector_weights: Optional sector preference multipliers.
            objective_weights: Relative weights for priority, impact, beneficiaries.
            taluka_filter: Optional taluka filter.
            enforce_dependencies: Whether to respect prerequisite constraints.
            enforce_mutual_exclusion: At most 1 project per sector in the same village.

        Returns:
            Dict containing selected_projects, rejected_projects, total_cost,
            remaining_budget, estimated_beneficiaries, objective_value, solver_status.
        """
        start_time = time.time()

        # 1. Validation & Input Handling
        is_valid, error_msg = OptimizationConstraintsManager.validate_inputs(
            budget_lakhs, projects or STANDARD_PROJECT_CATALOGUE
        )
        if not is_valid:
            return {
                "selected_projects": [],
                "rejected_projects": [],
                "total_cost": 0.0,
                "remaining_budget": max(0.0, budget_lakhs),
                "estimated_beneficiaries": 0,
                "objective_value": 0.0,
                "solver_status": "INFEASIBLE",
                "message": error_msg,
                "execution_time_ms": 0.0,
            }

        # Select candidate projects
        candidate_projects = projects if projects is not None else self.get_catalogue(taluka_filter=taluka_filter)

        if budget_lakhs == 0 or len(candidate_projects) == 0:
            return {
                "selected_projects": [],
                "rejected_projects": [
                    {**p, "rejection_reason": "Zero available budget ceiling" if budget_lakhs == 0 else "No candidate projects"}
                    for p in candidate_projects
                ],
                "total_cost": 0.0,
                "remaining_budget": 0.0,
                "estimated_beneficiaries": 0,
                "objective_value": 0.0,
                "solver_status": "OPTIMAL" if budget_lakhs == 0 else "INFEASIBLE",
                "message": "Zero budget provided; no projects allocated.",
                "execution_time_ms": round((time.time() - start_time) * 1000, 2),
            }

        # 2. Compute individual benefits and BCR
        for p in candidate_projects:
            benefit = compute_project_benefit(p, sector_weights=sector_weights, objective_weights=objective_weights)
            p["calculated_benefit"] = benefit
            p["benefit_cost_ratio"] = compute_benefit_cost_ratio(benefit, float(p["estimated_cost"]))

        # 3. Create OR-Tools MIP Solver
        solver = pywraplp.Solver.CreateSolver(self.solver_name)
        if not solver:
            # Fallback to CBC if SCIP is unavailable
            solver = pywraplp.Solver.CreateSolver("CBC")
        if not solver:
            raise RuntimeError("Unable to create Google OR-Tools linear solver (SCIP/CBC).")

        # 4. Binary Decision Variables x_j in {0, 1}
        variables: Dict[str, pywraplp.Variable] = {}
        for p in candidate_projects:
            pid = str(p["id"])
            variables[pid] = solver.BoolVar(f"x_{pid}")

        # 5. Apply Constraints
        # Total Budget Constraint
        OptimizationConstraintsManager.add_budget_constraint(
            solver, variables, candidate_projects, budget_lakhs
        )

        # Eligibility Constraint
        OptimizationConstraintsManager.add_eligibility_constraints(
            solver, variables, candidate_projects
        )

        # Dependency Constraints (Prerequisites)
        if enforce_dependencies:
            OptimizationConstraintsManager.add_dependency_constraints(
                solver, variables, candidate_projects
            )

        # Mutual Exclusion Constraints
        if enforce_mutual_exclusion:
            OptimizationConstraintsManager.add_village_sector_mutual_exclusion(
                solver, variables, candidate_projects
            )

        # 6. Objective Function: Maximize Sum(benefit_j * x_j)
        objective = solver.Objective()
        for p in candidate_projects:
            pid = str(p["id"])
            objective.SetCoefficient(variables[pid], float(p["calculated_benefit"]))
        objective.SetMaximization()

        # 7. Solve
        status_code = solver.Solve()

        # 8. Extract Results
        selected: List[Dict[str, Any]] = []
        rejected: List[Dict[str, Any]] = []
        total_cost = 0.0
        total_beneficiaries = 0
        total_objective = 0.0

        status_map = {
            pywraplp.Solver.OPTIMAL: "OPTIMAL",
            pywraplp.Solver.FEASIBLE: "FEASIBLE",
            pywraplp.Solver.INFEASIBLE: "INFEASIBLE",
            pywraplp.Solver.UNBOUNDED: "UNBOUNDED",
            pywraplp.Solver.ABNORMAL: "ABNORMAL",
            pywraplp.Solver.NOT_SOLVED: "NOT_SOLVED",
        }
        solver_status = status_map.get(status_code, "UNKNOWN")

        if status_code in (pywraplp.Solver.OPTIMAL, pywraplp.Solver.FEASIBLE):
            for p in candidate_projects:
                pid = str(p["id"])
                val = variables[pid].solution_value()
                p_copy = dict(p)

                if val > 0.5:
                    selected.append(p_copy)
                    total_cost += float(p["estimated_cost"])
                    total_beneficiaries += int(p.get("estimated_beneficiaries", 0))
                    total_objective += float(p["calculated_benefit"])
                else:
                    # Determine specific rejection reason
                    if not p.get("is_eligible", True):
                        reason = "Project ineligible due to regulatory/clearance status"
                    elif p.get("dependencies"):
                        unmet = [d for d in p["dependencies"] if variables.get(str(d)) and variables[str(d)].solution_value() < 0.5]
                        if unmet:
                            reason = f"Prerequisite project #{unmet[0]} not selected"
                        else:
                            reason = "Insufficient budget for marginal benefit"
                    elif float(p["estimated_cost"]) > (budget_lakhs - total_cost):
                        reason = f"Cost (₹{p['estimated_cost']}L) exceeds remaining budget (₹{round(budget_lakhs - total_cost, 1)}L)"
                    else:
                        reason = "Sub-optimal benefit-cost ratio compared to selected projects"

                    p_copy["rejection_reason"] = reason
                    rejected.append(p_copy)
        else:
            rejected = [
                {**p, "rejection_reason": f"Solver status: {solver_status}"}
                for p in candidate_projects
            ]

        # 9. Compute Breakdown Statistics
        sector_breakdown: Dict[str, float] = {}
        taluka_breakdown: Dict[str, float] = {}

        for p in selected:
            sec = p["sector"]
            tal = p["taluka"]
            cost = float(p["estimated_cost"])
            sector_breakdown[sec] = round(sector_breakdown.get(sec, 0.0) + cost, 2)
            taluka_breakdown[tal] = round(taluka_breakdown.get(tal, 0.0) + cost, 2)

        elapsed_ms = round((time.time() - start_time) * 1000, 2)
        remaining_budget = round(max(0.0, budget_lakhs - total_cost), 2)

        return {
            "selected_projects": selected,
            "rejected_projects": rejected,
            "total_budget_lakhs": round(budget_lakhs, 2),
            "total_cost": round(total_cost, 2),
            "total_allocated_lakhs": round(total_cost, 2),
            "remaining_budget": remaining_budget,
            "remaining_budget_lakhs": remaining_budget,
            "estimated_beneficiaries": total_beneficiaries,
            "total_beneficiaries": total_beneficiaries,
            "objective_value": round(total_objective, 3),
            "solver_status": solver_status,
            "status": solver_status,
            "selected_count": len(selected),
            "rejected_count": len(rejected),
            "sector_breakdown": sector_breakdown,
            "taluka_breakdown": taluka_breakdown,
            "execution_time_ms": elapsed_ms,
        }


# Singleton instance
ortools_budget_optimizer = BudgetOptimizer()

# Newer code used this descriptive name.  Keep both names bound to the same
# implementation so old services and new imports retain the direct, lakh-based
# optimizer contract.
ORToolsBudgetOptimizer = BudgetOptimizer

__all__ = [
    "BudgetOptimizer",
    "ORToolsBudgetOptimizer",
    "ortools_budget_optimizer",
    "STANDARD_PROJECT_CATALOGUE",
    "NAGPUR_TALUKAS",
]


if __name__ == "__main__":
    opt = BudgetOptimizer()
    print("Testing OR-Tools Budget Optimizer with ₹150.0 Lakhs budget...")
    res = opt.optimize(budget_lakhs=150.0)
    print(f"Solver Status: {res['solver_status']}")
    print(f"Total Allocated: ₹{res['total_cost']} Lakhs / ₹150.0 Lakhs")
    print(f"Remaining Budget: ₹{res['remaining_budget']} Lakhs")
    print(f"Selected Projects Count: {res['selected_count']}")
    print(f"Rejected Projects Count: {res['rejected_count']}")
    print(f"Total Beneficiaries: {res['estimated_beneficiaries']:,}")
    print(f"Total Objective Value: {res['objective_value']}")
    print(f"Execution Time: {res['execution_time_ms']} ms")
    print("\nSelected Projects Sample:")
    for sp in res["selected_projects"][:3]:
        print(f"  - [{sp['sector']}] {sp['name']} (₹{sp['estimated_cost']}L, BCR: {sp['benefit_cost_ratio']})")
