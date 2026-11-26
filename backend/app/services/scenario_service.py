"""
Nagpur Rural Advanced Budget Optimization & What-If Scenario Simulator
Extends Google OR-Tools binary integer programming engine to support custom project parameter
adjustments (costs, priorities, beneficiaries, impact, eligibility) and cross-budget scenario comparisons.
"""

import copy
import json
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime, timezone
from sqlalchemy.orm import Session

from backend.app.models.project import Project
from backend.app.models.scenario_result import ScenarioResult, ScenarioSelectedProject
from backend.app.schemas.scenario import (
    ScenarioRunRequest,
    ProjectModification,
    ScenarioComparisonCard,
)
from optimization.budget_optimizer import (
    BudgetOptimizer,
    ortools_budget_optimizer,
    STANDARD_PROJECT_CATALOGUE,
)

logger = logging.getLogger("scenario_simulator")

# Canonical Scenario Presets for Nagpur Rural Decision-Support
CANONICAL_SCENARIO_BUDGETS = [
    {"name": "Scenario ₹30 Lakh", "budget_lakhs": 30.0, "label": "₹30 Lakh (Conservative Allocation)"},
    {"name": "Scenario ₹50 Lakh", "budget_lakhs": 50.0, "label": "₹50 Lakh (Baseline Plan)"},
    {"name": "Scenario ₹75 Lakh", "budget_lakhs": 75.0, "label": "₹75 Lakh (Accelerated Growth)"},
    {"name": "Scenario ₹1 Crore", "budget_lakhs": 100.0, "label": "₹1 Crore (Priority Saturation)"},
]

ASSUMPTION_DISCLAIMER = (
    "Beneficiary counts and developmental impact scores are mathematical model estimates based on "
    "Census 2011 village demographics and documented project parameters, not guaranteed empirical outcomes."
)


class ScenarioSimulatorService:
    def __init__(self):
        self.optimizer = BudgetOptimizer()

    def run_scenario(
        self,
        db: Optional[Session],
        req: ScenarioRunRequest
    ) -> Dict[str, Any]:
        """
        Executes Google OR-Tools MIP solver with custom modified project parameters
        (costs, priorities, beneficiaries, impact, eligibility) and persists scenario results.
        """
        # 1. Prepare Base Candidate Projects
        candidate_projects = [copy.deepcopy(p) for p in ortools_budget_optimizer.get_catalogue(taluka_filter=req.taluka_filter)]

        # 2. Apply Custom Officer Modifications
        modifications_map: Dict[int, ProjectModification] = {}
        if req.project_modifications:
            for mod in req.project_modifications:
                modifications_map[mod.id] = mod

        applied_mods_count = 0
        for p in candidate_projects:
            pid = p["id"]
            if pid in modifications_map:
                applied_mods_count += 1
                mod = modifications_map[pid]
                if mod.estimated_cost is not None:
                    p["estimated_cost"] = float(mod.estimated_cost)
                if mod.priority_score is not None:
                    p["priority_score"] = float(mod.priority_score)
                if mod.estimated_beneficiaries is not None:
                    p["estimated_beneficiaries"] = int(mod.estimated_beneficiaries)
                if mod.expected_impact is not None:
                    p["expected_impact"] = float(mod.expected_impact)
                if mod.is_eligible is not None:
                    p["is_eligible"] = bool(mod.is_eligible)

        # 3. Format Sector Weights
        weights_dict = None
        if req.sector_weights:
            sw = req.sector_weights
            weights_dict = {
                "Water": sw.water,
                "Roads": sw.roads,
                "Sanitation": sw.sanitation,
                "Healthcare": sw.healthcare or sw.health or 0.17,
                "Education": sw.education,
                "Electricity": sw.electricity or sw.power or 0.10,
            }

        # 4. Execute OR-Tools Optimization Solver
        solver_res = self.optimizer.optimize(
            budget_lakhs=req.budget_lakhs,
            projects=candidate_projects,
            sector_weights=weights_dict,
            taluka_filter=req.taluka_filter,
            enforce_dependencies=True,
            enforce_mutual_exclusion=False,
        )

        selected_projects = solver_res.get("selected_projects", [])
        rejected_projects = solver_res.get("rejected_projects", [])
        total_cost = solver_res.get("total_cost", 0.0)
        remaining_budget = solver_res.get("remaining_budget", 0.0)
        total_beneficiaries = solver_res.get("estimated_beneficiaries", 0)
        objective_val = solver_res.get("objective_value", 0.0)
        solver_status = solver_res.get("solver_status", "OPTIMAL")

        utilization_pct = round((total_cost / req.budget_lakhs) * 100.0, 1) if req.budget_lakhs > 0 else 0.0

        # 5. Calculate Sector Breakdown
        sector_breakdown: Dict[str, Dict[str, Any]] = {}
        for p in selected_projects:
            sec = p.get("sector", "Other")
            if sec not in sector_breakdown:
                sector_breakdown[sec] = {"total_cost": 0.0, "count": 0, "beneficiaries": 0}
            sector_breakdown[sec]["total_cost"] = round(sector_breakdown[sec]["total_cost"] + float(p["estimated_cost"]), 2)
            sector_breakdown[sec]["count"] += 1
            sector_breakdown[sec]["beneficiaries"] += int(p.get("estimated_beneficiaries", 0))

        # 6. Database Persistence
        saved_id = None
        if db and req.save_to_db:
            try:
                now = datetime.now(timezone.utc)
                scenario_name = req.scenario_name or f"What-If ₹{req.budget_lakhs} Lakh"

                param_adjustments = {
                    "budget_lakhs": req.budget_lakhs,
                    "taluka_filter": req.taluka_filter,
                    "modifications_count": applied_mods_count,
                    "modifications": [m.dict() for m in (req.project_modifications or [])],
                }
                projected_outcomes = {
                    "total_cost": total_cost,
                    "remaining_budget": remaining_budget,
                    "budget_utilization_pct": utilization_pct,
                    "estimated_beneficiaries": total_beneficiaries,
                    "objective_value": objective_val,
                    "solver_status": solver_status,
                    "selected_count": len(selected_projects),
                    "rejected_count": len(rejected_projects),
                    "selected_projects": selected_projects,
                    "sector_breakdown": sector_breakdown,
                }
                comparison_metrics = {
                    "baseline_budget": 50.0,
                    "budget_delta_pct": round(((req.budget_lakhs - 50.0) / 50.0) * 100.0, 1),
                }

                scenario_record = ScenarioResult(
                    scenario_name=scenario_name,
                    description=req.description or f"What-If optimization run for budget ₹{req.budget_lakhs} Lakhs.",
                    baseline_budget=50.0,
                    modified_budget=float(req.budget_lakhs),
                    budget_delta_pct=round(((req.budget_lakhs - 50.0) / 50.0) * 100.0, 1),
                    total_cost=total_cost,
                    remaining_budget=remaining_budget,
                    estimated_beneficiaries=total_beneficiaries,
                    objective_value=objective_val,
                    selected_projects_count=len(selected_projects),
                    status=solver_status,
                    parameter_adjustments_json=json.dumps(param_adjustments),
                    projected_outcomes_json=json.dumps(projected_outcomes),
                    comparison_metrics_json=json.dumps(comparison_metrics),
                    created_at=now,
                )
                db.add(scenario_record)
                db.flush()

                # Add scenario selected projects junction records
                for p in selected_projects:
                    pid = p.get("id")
                    if pid:
                        exists = db.query(Project).filter(Project.id == pid).first()
                        if exists:
                            junc = ScenarioSelectedProject(
                                scenario_result_id=scenario_record.id,
                                project_id=pid,
                                allocated_cost=float(p.get("estimated_cost", 0.0)),
                                benefit_score=float(p.get("calculated_benefit", 0.0)),
                            )
                            db.add(junc)

                db.commit()
                saved_id = scenario_record.id
            except Exception as e:
                logger.error(f"Failed to persist scenario: {e}")
                db.rollback()

        return {
            "scenario_id": saved_id,
            "scenario_name": req.scenario_name or f"What-If ₹{req.budget_lakhs} Lakh",
            "description": req.description,
            "budget_lakhs": float(req.budget_lakhs),
            "total_cost": total_cost,
            "remaining_budget": remaining_budget,
            "budget_utilization_pct": utilization_pct,
            "estimated_beneficiaries": total_beneficiaries,
            "objective_value": objective_val,
            "selected_projects_count": len(selected_projects),
            "rejected_projects_count": len(rejected_projects),
            "solver_status": solver_status,
            "selected_projects": selected_projects,
            "rejected_projects": rejected_projects,
            "sector_breakdown": sector_breakdown,
            "modifications_applied_count": applied_mods_count,
            "assumption_disclaimer": ASSUMPTION_DISCLAIMER,
            "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }

    def compare_preset_scenarios(
        self,
        db: Optional[Session],
        project_modifications: Optional[List[ProjectModification]] = None,
        taluka_filter: str = "All"
    ) -> Dict[str, Any]:
        """
        Executes and compares the 4 canonical government allocation scenarios:
        ₹30 Lakh, ₹50 Lakh, ₹75 Lakh, and ₹1 Crore.
        Never hardcoded: executes OR-Tools MIP solver for each scenario.
        """
        return self.compare_custom_scenarios(
            db=db,
            budgets=[30.0, 50.0, 75.0, 100.0],
            project_modifications=project_modifications,
            taluka_filter=taluka_filter,
            save_to_db=False,
        )

    def compare_custom_scenarios(
        self,
        db: Optional[Session],
        budgets: Optional[List[float]] = None,
        project_modifications: Optional[List[ProjectModification]] = None,
        taluka_filter: str = "All",
        save_to_db: bool = False,
    ) -> Dict[str, Any]:
        """
        Runs optimization engine separately for every scenario budget specified.
        Compares: Selected Projects, Total Expenditure, Remaining Budget, Expected Beneficiaries, Total Development Benefit.
        Changing a budget executes the solver again.
        """
        if not budgets or len(budgets) == 0:
            budget_configs = CANONICAL_SCENARIO_BUDGETS
        else:
            budget_configs = []
            for b in budgets:
                b_float = float(b)
                # Resolve Lakhs vs INR
                b_lakhs = round(b_float / 100000.0, 2) if b_float > 10000.0 else b_float
                if b_lakhs >= 100.0:
                    label = f"₹{round(b_lakhs/100.0, 2)} Crore"
                else:
                    label = f"₹{b_lakhs} Lakh"
                budget_configs.append({
                    "name": f"Scenario {label}",
                    "budget_lakhs": b_lakhs,
                    "label": label,
                })

        scenario_results: List[Dict[str, Any]] = []
        selected_project_ids_per_scenario: Dict[str, set] = {}

        prev_beneficiaries = 0
        prev_objective = 0.0

        for cfg in budget_configs:
            req = ScenarioRunRequest(
                scenario_name=cfg["name"],
                description=cfg.get("label", cfg["name"]),
                budget_lakhs=cfg["budget_lakhs"],
                project_modifications=project_modifications or [],
                taluka_filter=taluka_filter,
                save_to_db=save_to_db,
            )
            res = self.run_scenario(db=db, req=req)

            b_gain = res["estimated_beneficiaries"] - prev_beneficiaries
            obj_gain = round(res["objective_value"] - prev_objective, 2)
            prev_beneficiaries = res["estimated_beneficiaries"]
            prev_objective = res["objective_value"]

            card = {
                "scenario_name": cfg["name"],
                "label": cfg.get("label", cfg["name"]),
                "budget_lakhs": res["budget_lakhs"],
                "budget_inr": round(res["budget_lakhs"] * 100000.0, 2),
                "total_cost": res["total_cost"],
                "total_cost_inr": round(res["total_cost"] * 100000.0, 2),
                "remaining_budget": res["remaining_budget"],
                "remaining_budget_inr": round(res["remaining_budget"] * 100000.0, 2),
                "budget_utilization_pct": res["budget_utilization_pct"],
                "estimated_beneficiaries": res["estimated_beneficiaries"],
                "objective_value": res["objective_value"],
                "selected_projects_count": res["selected_projects_count"],
                "marginal_beneficiaries_gain": b_gain,
                "marginal_objective_gain": obj_gain,
            }
            scenario_results.append(card)

            selected_ids = set(p["id"] for p in res["selected_projects"])
            selected_project_ids_per_scenario[cfg["name"]] = selected_ids

        # Build Project Selection Matrix
        candidate_projects = ortools_budget_optimizer.get_catalogue(taluka_filter=taluka_filter)
        project_matrix: List[Dict[str, Any]] = []

        for p in candidate_projects:
            pid = p["id"]
            row = {
                "id": pid,
                "name": p["name"],
                "village_name": p["village_name"],
                "taluka": p["taluka"],
                "sector": p["sector"],
                "estimated_cost": p["estimated_cost"],
                "priority_score": p["priority_score"],
                "estimated_beneficiaries": p["estimated_beneficiaries"],
                "expected_impact": p["expected_impact"],
                "is_eligible": p["is_eligible"],
            }
            # Add dynamic selection flags for each scenario
            for cfg in budget_configs:
                s_name = cfg["name"]
                key = f"selected_at_{s_name.replace(' ', '_').replace('₹', '').replace('.', '_')}"
                row[key] = pid in selected_project_ids_per_scenario.get(s_name, set())

            # Legacy compatibility flags
            row["selected_at_30L"] = pid in selected_project_ids_per_scenario.get("Scenario ₹30 Lakh", set())
            row["selected_at_50L"] = pid in selected_project_ids_per_scenario.get("Scenario ₹50 Lakh", set())
            row["selected_at_75L"] = pid in selected_project_ids_per_scenario.get("Scenario ₹75 Lakh", set())
            row["selected_at_100L"] = pid in selected_project_ids_per_scenario.get("Scenario ₹1 Crore", set())

            project_matrix.append(row)

        return {
            "scenarios": scenario_results,
            "project_selection_matrix": project_matrix,
            "total_candidate_projects": len(candidate_projects),
            "assumption_disclaimer": ASSUMPTION_DISCLAIMER,
        }

    def get_all_scenarios(self, db: Session, limit: int = 50) -> List[Dict[str, Any]]:
        """Retrieves history of persisted scenario simulations."""
        records = db.query(ScenarioResult).order_by(ScenarioResult.created_at.desc()).limit(limit).all()
        results = []
        for r in records:
            outcomes = {}
            if r.projected_outcomes_json:
                try:
                    outcomes = json.loads(r.projected_outcomes_json)
                except Exception:
                    outcomes = {}

            results.append({
                "scenario_id": r.id,
                "scenario_name": r.scenario_name,
                "description": r.description,
                "budget_lakhs": r.modified_budget,
                "total_cost": outcomes.get("total_cost", r.total_cost or 0.0),
                "remaining_budget": outcomes.get("remaining_budget", r.remaining_budget or 0.0),
                "budget_utilization_pct": outcomes.get("budget_utilization_pct", 0.0),
                "estimated_beneficiaries": outcomes.get("estimated_beneficiaries", r.estimated_beneficiaries or 0),
                "objective_value": outcomes.get("objective_value", r.objective_value or 0.0),
                "selected_projects_count": outcomes.get("selected_count", r.selected_projects_count or 0),
                "created_at": (r.created_at.strftime("%Y-%m-%dT%H:%M:%SZ") if r.created_at else None),
            })
        return results

    def get_scenario_by_id(self, db: Session, scenario_id: int) -> Optional[Dict[str, Any]]:
        """Retrieves full details and project breakdown for a specific persisted scenario."""
        r = db.query(ScenarioResult).filter(ScenarioResult.id == scenario_id).first()
        if not r:
            return None

        outcomes = {}
        adjustments = {}
        if r.projected_outcomes_json:
            try:
                outcomes = json.loads(r.projected_outcomes_json)
            except Exception:
                outcomes = {}

        if r.parameter_adjustments_json:
            try:
                adjustments = json.loads(r.parameter_adjustments_json)
            except Exception:
                adjustments = {}

        return {
            "scenario_id": r.id,
            "scenario_name": r.scenario_name,
            "description": r.description,
            "budget_lakhs": r.modified_budget,
            "baseline_budget": r.baseline_budget,
            "budget_delta_pct": r.budget_delta_pct,
            "total_cost": outcomes.get("total_cost", r.total_cost or 0.0),
            "remaining_budget": outcomes.get("remaining_budget", r.remaining_budget or 0.0),
            "budget_utilization_pct": outcomes.get("budget_utilization_pct", 0.0),
            "estimated_beneficiaries": outcomes.get("estimated_beneficiaries", r.estimated_beneficiaries or 0),
            "objective_value": outcomes.get("objective_value", r.objective_value or 0.0),
            "solver_status": outcomes.get("solver_status", r.status or "OPTIMAL"),
            "selected_projects_count": outcomes.get("selected_count", r.selected_projects_count or 0),
            "rejected_projects_count": outcomes.get("rejected_count", 0),
            "selected_projects": outcomes.get("selected_projects", []),
            "sector_breakdown": outcomes.get("sector_breakdown", {}),
            "parameter_adjustments": adjustments,
            "assumption_disclaimer": ASSUMPTION_DISCLAIMER,
            "created_at": (r.created_at.strftime("%Y-%m-%dT%H:%M:%SZ") if r.created_at else None),
        }


scenario_service = ScenarioSimulatorService()
