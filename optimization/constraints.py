"""
Google OR-Tools Budget Optimization Engine
Nagpur District Rural Development Decision-Support System

Module: optimization/constraints.py
Description:
Constraint formulations and mathematical bounds for the project selection model
using Google OR-Tools (Linear / Mixed-Integer Programming Solver).
"""

from typing import Dict, List, Any, Tuple, Optional
from ortools.linear_solver import pywraplp


class OptimizationConstraintsManager:
    """
    Manages and applies mathematical constraints to the OR-Tools solver instance.
    """

    @staticmethod
    def validate_inputs(
        budget_lakhs: float, projects: List[Dict[str, Any]]
    ) -> Tuple[bool, Optional[str]]:
        """
        Validates input parameters before initiating solver branch-and-bound.
        """
        if budget_lakhs < 0:
            return False, "Budget cannot be negative."
        if not projects:
            return False, "Candidate projects list is empty."
        return True, None

    @staticmethod
    def add_budget_constraint(
        solver: pywraplp.Solver,
        variables: Dict[str, pywraplp.Variable],
        projects: List[Dict[str, Any]],
        max_budget: float,
    ) -> pywraplp.Constraint:
        """
        Total Cost Constraint:
        sum(cost_j * x_j) <= max_budget
        """
        budget_constraint = solver.Constraint(0.0, float(max_budget), "Total_Budget_Ceiling")
        for p in projects:
            p_id = str(p["id"])
            if p_id in variables:
                budget_constraint.SetCoefficient(variables[p_id], float(p["estimated_cost"]))
        return budget_constraint

    @staticmethod
    def add_eligibility_constraints(
        solver: pywraplp.Solver,
        variables: Dict[str, pywraplp.Variable],
        projects: List[Dict[str, Any]],
    ) -> int:
        """
        Ineligible projects cannot be selected:
        x_j == 0 for all projects where is_eligible is False
        """
        ineligible_count = 0
        for p in projects:
            p_id = str(p["id"])
            if not p.get("is_eligible", True) and p_id in variables:
                c = solver.Constraint(0.0, 0.0, f"Ineligible_{p_id}")
                c.SetCoefficient(variables[p_id], 1.0)
                ineligible_count += 1
        return ineligible_count

    @staticmethod
    def add_dependency_constraints(
        solver: pywraplp.Solver,
        variables: Dict[str, pywraplp.Variable],
        projects: List[Dict[str, Any]],
    ) -> int:
        """
        Project Prerequisites / Dependencies:
        If project B depends on project A, project B can only be selected if project A is selected:
        x_B <= x_A  <=>  x_B - x_A <= 0
        """
        dep_count = 0
        project_ids = {str(p["id"]) for p in projects}

        for p in projects:
            b_id = str(p["id"])
            dependencies = p.get("dependencies", []) or []

            for a_id_raw in dependencies:
                a_id = str(a_id_raw)
                if b_id in variables and a_id in variables and a_id in project_ids:
                    # x_B - x_A <= 0  <=> -infinity <= x_B - x_A <= 0
                    c = solver.Constraint(-solver.infinity(), 0.0, f"Dependency_{b_id}_requires_{a_id}")
                    c.SetCoefficient(variables[b_id], 1.0)
                    c.SetCoefficient(variables[a_id], -1.0)
                    dep_count += 1

        return dep_count

    @staticmethod
    def add_village_sector_mutual_exclusion(
        solver: pywraplp.Solver,
        variables: Dict[str, pywraplp.Variable],
        projects: List[Dict[str, Any]],
        max_per_village_sector: int = 1,
    ) -> int:
        """
        Prevents redundant overlapping projects in the exact same sector for the same village:
        sum(x_j for j in (village_v, sector_s)) <= max_per_village_sector
        """
        groups: Dict[Tuple[str, str], List[str]] = {}
        for p in projects:
            v_name = str(p.get("village_name", p.get("village_id", "")))
            sector = str(p.get("sector", "")).lower()
            key = (v_name, sector)
            if key not in groups:
                groups[key] = []
            groups[key].append(str(p["id"]))

        constraint_count = 0
        for (v_name, sector), p_ids in groups.items():
            if len(p_ids) > max_per_village_sector:
                c = solver.Constraint(
                    0.0,
                    float(max_per_village_sector),
                    f"MutualExclusion_{v_name}_{sector}",
                )
                for pid in p_ids:
                    if pid in variables:
                        c.SetCoefficient(variables[pid], 1.0)
                constraint_count += 1

        return constraint_count
