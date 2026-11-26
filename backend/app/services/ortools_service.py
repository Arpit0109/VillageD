import math
import time
import json
import uuid
import logging
from datetime import datetime, timezone
from typing import Dict, List, Any, Optional
from sqlalchemy.orm import Session, joinedload
from ortools.linear_solver import pywraplp

from backend.app.models.project import Project
from backend.app.models.village import Village
from backend.app.models.optimization_result import OptimizationResult, OptimizationSelectedProject
from backend.app.schemas.optimization import (
    OptimizationRequest,
    OptimizationResultResponse,
    VillageAllocation,
)
from optimization.objective import (
    compute_project_benefit,
    compute_benefit_cost_ratio,
    DEFAULT_SECTOR_WEIGHTS,
    DEFAULT_OBJECTIVE_WEIGHTS,
    normalize_sector,
)
from optimization.budget_optimizer import STANDARD_PROJECT_CATALOGUE

logger = logging.getLogger("uvicorn")


INTERVENTION_CATALOG = {
    "water": {
        "name": "Piped Drinking Water & Water Purification Plant",
        "base_cost_lakhs": 18.0,
        "impact_score": 22.0,
        "trigger": lambda v: getattr(v, "tap_water_coverage_pct", 50.0) < 70.0,
    },
    "roads": {
        "name": "All-Weather Pucca Road & Culvert Construction",
        "base_cost_lakhs": 28.0,
        "impact_score": 18.0,
        "trigger": lambda v: not getattr(v, "pucca_road_access", True) or getattr(v, "distance_to_subdistrict_hq_km", 10.0) > 15.0,
    },
    "sanitation": {
        "name": "Covered Drainage Network & Solid Waste Facility",
        "base_cost_lakhs": 14.0,
        "impact_score": 16.0,
        "trigger": lambda v: getattr(v, "drainage_type", "None") in ["None", "Open"] or getattr(v, "latrine_coverage_pct", 50.0) < 65.0,
    },
    "health": {
        "name": "Primary Health Sub-Centre Infrastructure Upgrade",
        "base_cost_lakhs": 12.0,
        "impact_score": 14.0,
        "trigger": lambda v: getattr(v, "distance_to_phc_km", 10.0) > 5.0 or not getattr(v, "sub_centre_available", True),
    },
    "power": {
        "name": "Solar Agricultural Feeder & Solar Street Lighting",
        "base_cost_lakhs": 10.0,
        "impact_score": 10.0,
        "trigger": lambda v: getattr(v, "electricity_domestic_hrs", 16.0) < 18.0 or getattr(v, "electricity_agri_hrs", 6.0) < 8.0,
    },
    "education": {
        "name": "Smart Classroom & School Sanitation Modernization",
        "base_cost_lakhs": 8.0,
        "impact_score": 9.0,
        "trigger": lambda v: getattr(v, "middle_school_count", 0) == 0 or getattr(v, "literacy_rate", 70.0) < 75.0,
    },
}


def _parse_dependencies(dep_val: Any) -> List[int]:
    if isinstance(dep_val, list):
        return [int(x) for x in dep_val if str(x).isdigit()]
    if isinstance(dep_val, str) and dep_val.strip():
        try:
            parsed = json.loads(dep_val)
            if isinstance(parsed, list):
                return [int(x) for x in parsed if str(x).isdigit()]
        except Exception:
            pass
    return []


class ORToolsServiceWrapper:
    def __init__(self, solver_name: str = "SCIP"):
        self.solver_name = solver_name

    def load_candidate_projects_from_db(
        self,
        db: Session,
        village_id: Optional[int] = None,
        taluka_filter: Optional[str] = "All",
        sector_filter: Optional[str] = "All",
        min_priority: Optional[float] = None,
    ) -> List[Dict[str, Any]]:
        """
        Retrieves candidate projects directly from PostgreSQL / SQLite database with village demographic context.
        """
        query = db.query(Project).options(joinedload(Project.village))

        if village_id is not None:
            query = query.filter(Project.village_id == village_id)

        if taluka_filter and taluka_filter.strip().lower() != "all":
            from sqlalchemy import func
            query = query.join(Project.village).filter(func.lower(func.trim(Village.sub_district)) == taluka_filter.strip().lower())

        if sector_filter and normalize_sector(sector_filter) != "all":
            sector_key = normalize_sector(sector_filter)
            aliases = {"healthcare": ["healthcare", "health"], "electricity": ["electricity", "power"]}.get(sector_key, [sector_key])
            from sqlalchemy import func
            query = query.filter(func.lower(func.trim(Project.sector)).in_(aliases))

        db_projects = query.all()

        if not db_projects:
            # Fallback to standard catalogue if database table has no matching rows
            logger.info("No matching projects in database.")
            return []

        candidates: List[Dict[str, Any]] = []
        for p in db_projects:
            # Discard projects with invalid or negative cost
            cost_inr = float(p.estimated_cost or 0.0)
            if not math.isfinite(cost_inr) or cost_inr <= 0:
                continue

            cost_lakhs = cost_inr / 100000.0
            p_priority = int(p.priority if p.priority is not None else 3)
            p_score = float(p.priority_score if p.priority_score is not None else p_priority * 20.0)
            
            # Check minimum priority filter
            is_priority_eligible = True
            if min_priority is not None:
                if min_priority <= 5:
                    if p_priority < min_priority:
                        is_priority_eligible = False
                else:
                    if p_score < min_priority:
                        is_priority_eligible = False

            beneficiaries = int(p.beneficiaries_count or 0)
            if beneficiaries == 0 and p.village and p.village.demographics:
                beneficiaries = p.village.demographics.population_total or 0

            candidates.append({
                "id": p.id,
                "project_code": p.project_code,
                "name": p.title,
                "village_id": p.village_id,
                "village_name": p.village.village_name if p.village else f"Village #{p.village_id}",
                "taluka": p.village.sub_district if p.village else "Nagpur Rural",
                "sector": p.sector,
                "estimated_cost": cost_lakhs,
                "estimated_cost_inr": cost_inr,
                "priority": p_priority,
                "priority_score": p_score,
                "estimated_beneficiaries": beneficiaries,
                "expected_impact": float(p.expected_impact if p.expected_impact is not None else 75.0),
                "is_eligible": bool(p.is_eligible if p.is_eligible is not None else True) and is_priority_eligible,
                "priority_filter_passed": is_priority_eligible,
                "status": p.status or "Proposed",
                "dependencies": _parse_dependencies(p.dependencies),
            })

        return candidates

    def optimize(self, db: Optional[Session], req: OptimizationRequest) -> Dict[str, Any]:
        """
        Executes Google OR-Tools binary integer programming (0-1 Knapsack / MIP) budget optimization.
        Formulation:
            Variables: x_i in {0, 1} for each candidate project
            Objective: Maximize Sum( Benefit_i * x_i )
                Where Benefit_i = [ w_p * Priority_i + w_impact * Impact_i + w_bene * NormBeneficiaries_i ] * SectorWeight_i
            Subject to:
                1. Sum( Cost_i * x_i ) <= AvailableBudget
                2. x_B <= x_A for all prerequisite dependencies (Project B requires Project A)
                3. x_i == 0 if is_eligible is False or status == 'Completed'
                4. Sum( x_i ) <= max_projects (if specified)
        """
        start_time = time.time()
        budget_inr = float(req.budget_inr if req.budget_inr is not None else 5000000.0)
        budget_lakhs = budget_inr / 100000.0

        # 1. Fetch Candidate Projects
        candidate_projects: List[Dict[str, Any]] = []
        if req.projects is not None:
            candidate_projects = [dict(p) for p in req.projects]
        elif db is not None:
            candidate_projects = self.load_candidate_projects_from_db(
                db=db, village_id=req.village_id, taluka_filter=req.taluka_filter,
                sector_filter=req.sector_filter, min_priority=req.min_priority,
            )
        else:
            candidate_projects = [dict(p) for p in STANDARD_PROJECT_CATALOGUE]

        # Enforce scope for custom or catalogue candidates too; never substitute
        # unrelated sample projects when a database query returns no matches.
        candidates = []
        seen = set()
        for p in candidate_projects:
            if req.village_id is not None and str(p.get("village_id")) != str(req.village_id):
                continue
            if req.taluka_filter and req.taluka_filter.lower() != "all" and str(p.get("taluka", "")).lower() != req.taluka_filter.lower():
                continue
            if req.sector_filter and normalize_sector(req.sector_filter) != "all" and normalize_sector(p.get("sector")) != normalize_sector(req.sector_filter):
                continue
            if p.get("id") is None:
                raise ValueError("Every project must have an id")
            pid = str(p["id"])
            if pid in seen:
                raise ValueError(f"Duplicate project ID: {pid}")
            seen.add(pid)
            cost_inr = float(p["estimated_cost_inr"]) if p.get("estimated_cost_inr") is not None else float(p["estimated_cost"]) * 100000.0
            if not math.isfinite(cost_inr) or cost_inr <= 0:
                raise ValueError(f"Invalid cost for project {pid}")
            p["estimated_cost_inr"] = cost_inr
            p["estimated_cost"] = cost_inr / 100000.0
            p["priority"] = int(p.get("priority") if p.get("priority") is not None else 3)
            p["priority_score"] = float(p.get("priority_score") if p.get("priority_score") is not None else p["priority"] * 20.0)
            p["expected_impact"] = float(p.get("expected_impact") if p.get("expected_impact") is not None else 75.0)
            p["estimated_beneficiaries"] = max(0, int(p.get("estimated_beneficiaries") or 0))
            p["dependencies"] = _parse_dependencies(p.get("dependencies"))
            threshold = req.min_priority
            passed = threshold is None or (p["priority"] if threshold <= 5 else p["priority_score"]) >= threshold
            p["priority_filter_passed"] = bool(p.get("priority_filter_passed", True)) and passed
            candidates.append(p)
        candidate_projects = candidates

        # 2. Sector Weights
        weights_dict = dict(DEFAULT_SECTOR_WEIGHTS)
        if req.sector_weights:
            sw = req.sector_weights
            weights_dict = {
                "Water": sw.water,
                "Roads": sw.roads,
                "Sanitation": sw.sanitation,
                "Healthcare": sw.health if sw.health is not None else (sw.healthcare if sw.healthcare is not None else 0.17),
                "Education": sw.education,
                "Electricity": sw.power if sw.power is not None else (sw.electricity if sw.electricity is not None else 0.10),
            }

        # 3. Special Case: Zero Budget or No Candidate Projects
        if budget_lakhs <= 0 or len(candidate_projects) == 0:
            rejected = []
            for p in candidate_projects:
                reason = "Zero available budget ceiling" if budget_lakhs <= 0 else "No candidate projects matching filters"
                p_copy = dict(p)
                p_copy["rejection_reason"] = reason
                rejected.append(p_copy)

            exec_time = round((time.time() - start_time) * 1000, 2)
            return self._build_response_payload(
                req=req,
                budget_inr=budget_inr,
                budget_lakhs=budget_lakhs,
                selected=[],
                rejected=rejected,
                total_cost_lakhs=0.0,
                total_cost_inr=0.0,
                remaining_budget_lakhs=max(0.0, budget_lakhs),
                remaining_budget_inr=max(0.0, budget_inr),
                total_beneficiaries=0,
                objective_value=0.0,
                solver_status="OPTIMAL",
                execution_time_ms=exec_time,
                db=db
            )

        # 4. Compute Benefits and BCR
        for p in candidate_projects:
            benefit = compute_project_benefit(p, sector_weights=weights_dict)
            p["calculated_benefit"] = round(benefit, 3)
            p["benefit_cost_ratio"] = compute_benefit_cost_ratio(benefit, float(p["estimated_cost"]))

        # 5. Initialize OR-Tools Linear/MIP Solver
        solver = pywraplp.Solver.CreateSolver(self.solver_name)
        if not solver:
            solver = pywraplp.Solver.CreateSolver("CBC")
        if not solver:
            raise RuntimeError("Unable to initialize Google OR-Tools CBC/SCIP mathematical solver.")

        solver.SetTimeLimit(30000)

        # 6. Decision Variables: x_i in {0, 1}
        variables: Dict[str, pywraplp.Variable] = {}
        for p in candidate_projects:
            pid = str(p["id"])
            variables[pid] = solver.BoolVar(f"x_{pid}")

        # 7. Add Constraints
        # A. Budget Ceiling Constraint: Sum( cost_i * x_i ) <= budget_lakhs
        budget_constraint = solver.Constraint(0.0, float(budget_inr), "Total_Budget_Ceiling")
        for p in candidate_projects:
            pid = str(p["id"])
            budget_constraint.SetCoefficient(variables[pid], float(p["estimated_cost_inr"]))

        # B. Eligibility & Completed Constraint:
        # Projects not eligible or already completed must have x_i == 0
        for p in candidate_projects:
            pid = str(p["id"])
            is_eligible = p.get("is_eligible", True)
            status_val = (p.get("status") or "").lower()
            is_completed = status_val == "completed"
            passed_priority = p.get("priority_filter_passed", True)

            if not is_eligible or is_completed or not passed_priority:
                c = solver.Constraint(0.0, 0.0, f"Ineligible_Or_Completed_{pid}")
                c.SetCoefficient(variables[pid], 1.0)

        # Completed prerequisites are already satisfied. Missing or filtered-out
        # prerequisites cannot be silently ignored.
        completed_ids = {str(p["id"]) for p in candidate_projects if str(p.get("status") or "").lower() == "completed"}
        if req.enforce_dependencies and db is not None and req.projects is None:
            dependency_ids = {d for p in candidate_projects for d in p["dependencies"]}
            if dependency_ids:
                rows = db.query(Project.id).filter(Project.id.in_(dependency_ids), Project.status.ilike("completed")).all()
                completed_ids.update(str(row[0]) for row in rows)
        if req.enforce_dependencies:
            for p in candidate_projects:
                b_id = str(p["id"])
                for a_id in set(map(str, p["dependencies"])):
                    if a_id == b_id or a_id in completed_ids:
                        continue
                    if a_id in variables:
                        constraint = solver.Constraint(-solver.infinity(), 0.0, f"Dep_{b_id}_needs_{a_id}")
                        constraint.SetCoefficient(variables[b_id], 1.0)
                        constraint.SetCoefficient(variables[a_id], -1.0)
                    else:
                        variables[b_id].SetBounds(0.0, 0.0)

        # At most one project per village/sector if requested.
        groups = {}
        if req.enforce_mutual_exclusion:
            for p in candidate_projects:
                village = p.get("village_id")
                if village is None:
                    village = (p.get("taluka"), p.get("village_name"))
                key = (village, normalize_sector(p.get("sector")))
                groups.setdefault(key, []).append(str(p["id"]))
            for index, ids in enumerate(groups.values()):
                constraint = solver.Constraint(0.0, 1.0, f"Village_Sector_{index}")
                for pid in ids:
                    constraint.SetCoefficient(variables[pid], 1.0)

        # D. Optional Maximum Project Count Constraint: Sum( x_i ) <= max_projects
        if req.max_projects is not None and req.max_projects > 0:
            max_p_c = solver.Constraint(0.0, float(req.max_projects), "Max_Projects_Limit")
            for pid, var in variables.items():
                max_p_c.SetCoefficient(var, 1.0)

        # 8. Set Objective Function: Maximize Sum( benefit_i * x_i )
        objective = solver.Objective()
        for p in candidate_projects:
            pid = str(p["id"])
            objective.SetCoefficient(variables[pid], float(p["calculated_benefit"]))
        objective.SetMaximization()

        # 9. Solve
        status_code = solver.Solve()

        status_map = {
            pywraplp.Solver.OPTIMAL: "OPTIMAL",
            pywraplp.Solver.FEASIBLE: "FEASIBLE",
            pywraplp.Solver.INFEASIBLE: "INFEASIBLE",
            pywraplp.Solver.UNBOUNDED: "UNBOUNDED",
            pywraplp.Solver.ABNORMAL: "ABNORMAL",
            pywraplp.Solver.NOT_SOLVED: "NOT_SOLVED",
        }
        solver_status = status_map.get(status_code, "UNKNOWN")

        # 10. Process Selected and Rejected Projects
        selected: List[Dict[str, Any]] = []
        rejected: List[Dict[str, Any]] = []
        total_cost_lakhs = 0.0
        total_beneficiaries = 0
        total_objective = 0.0

        if status_code in (pywraplp.Solver.OPTIMAL, pywraplp.Solver.FEASIBLE):
            # First pass: collect selected projects
            for p in candidate_projects:
                pid = str(p["id"])
                val = variables[pid].solution_value()
                p_copy = dict(p)
                p_copy["allocated_cost"] = p["estimated_cost"]
                p_copy["allocated_cost_inr"] = p.get("estimated_cost_inr", round(p["estimated_cost"] * 100000.0, 2))

                if val > 0.5:
                    selected.append(p_copy)
                    total_cost_lakhs += float(p["estimated_cost"])
                    total_beneficiaries += int(p.get("estimated_beneficiaries", 0))
                    total_objective += float(p["calculated_benefit"])

            # Second pass: determine precise rejection reasons for unselected projects
            remaining_after_selected = max(0.0, budget_lakhs - total_cost_lakhs)
            selected_ids = {str(p["id"]) for p in selected}

            for p in candidate_projects:
                pid = str(p["id"])
                if pid in selected_ids:
                    continue

                p_copy = dict(p)
                # Check specific root rejection reason
                status_val = (p.get("status") or "").lower()
                if status_val == "completed":
                    reason = "Already completed: Project marked as completed in registry"
                elif not p.get("priority_filter_passed", True):
                    reason = f"Priority filter: Priority does not meet minimum threshold ({req.min_priority})"
                elif not p.get("is_eligible", True):
                    reason = "Not eligible: Marked ineligible due to technical or environmental status"
                elif req.enforce_dependencies and any(str(d) != pid and str(d) not in selected_ids | completed_ids for d in p["dependencies"]):
                    unmet = [d for d in p["dependencies"] if str(d) != pid and str(d) not in selected_ids | completed_ids]
                    reason = f"Prerequisite dependency: Required project #{unmet[0]} not selected"
                elif req.enforce_mutual_exclusion and any(pid in ids and selected_ids.intersection(ids) for ids in groups.values()):
                    reason = "Mutual exclusion: Another project in this village and sector was selected"
                elif req.max_projects is not None and len(selected) >= req.max_projects:
                    reason = f"Max project count: Portfolio reached limit of {req.max_projects} projects"
                elif float(p["estimated_cost"]) > remaining_after_selected:
                    reason = f"Budget constraint: Project cost (₹{p['estimated_cost']}L) exceeds remaining fiscal envelope (₹{round(remaining_after_selected, 2)}L)"
                else:
                    reason = "Not selected in the solver portfolio (objective trade-off or equivalent solution)"

                p_copy["rejection_reason"] = reason
                rejected.append(p_copy)

        else:
            # If solver failed
            for p in candidate_projects:
                p_copy = dict(p)
                p_copy["rejection_reason"] = f"Solver status: {solver_status}"
                rejected.append(p_copy)

        total_cost_inr = round(sum(float(p["estimated_cost_inr"]) for p in selected), 2)
        remaining_budget_inr = max(0.0, round(budget_inr - total_cost_inr, 2))
        total_cost_lakhs = total_cost_inr / 100000.0
        remaining_budget_lakhs = remaining_budget_inr / 100000.0
        exec_time = round((time.time() - start_time) * 1000, 2)

        return self._build_response_payload(
            req=req,
            budget_inr=budget_inr,
            budget_lakhs=budget_lakhs,
            selected=selected,
            rejected=rejected,
            total_cost_lakhs=total_cost_lakhs,
            total_cost_inr=total_cost_inr,
            remaining_budget_lakhs=remaining_budget_lakhs,
            remaining_budget_inr=remaining_budget_inr,
            total_beneficiaries=total_beneficiaries,
            objective_value=round(total_objective, 2),
            solver_status=solver_status,
            execution_time_ms=exec_time,
            db=db
        )

    def _build_response_payload(
        self,
        req: OptimizationRequest,
        budget_inr: float,
        budget_lakhs: float,
        selected: List[Dict[str, Any]],
        rejected: List[Dict[str, Any]],
        total_cost_lakhs: float,
        total_cost_inr: float,
        remaining_budget_lakhs: float,
        remaining_budget_inr: float,
        total_beneficiaries: int,
        objective_value: float,
        solver_status: str,
        execution_time_ms: float,
        db: Optional[Session]
    ) -> Dict[str, Any]:
        """
        Builds rich structured response, formats charts data, and persists optimization run to database.
        """
        run_id = f"OPT-NGP-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:4].upper()}"
        budget_utilization = round((total_cost_lakhs / budget_lakhs) * 100.0, 1) if budget_lakhs > 0 else 0.0

        # Sector breakdown
        sector_breakdown: Dict[str, float] = {}
        beneficiaries_by_sector: Dict[str, int] = {}
        for p in selected:
            sec = p.get("sector", "Other")
            sector_breakdown[sec] = sector_breakdown.get(sec, 0.0) + float(p["estimated_cost"])
            beneficiaries_by_sector[sec] = beneficiaries_by_sector.get(sec, 0) + int(p.get("estimated_beneficiaries", 0))

        # Rejected cost
        rejected_cost_lakhs = round(sum(float(p["estimated_cost"]) for p in rejected), 2)

        # Pre-packaged Chart Data
        charts_data = {
            "sector_allocation": [
                {"sector": sec, "cost_lakhs": cost, "cost_inr": round(cost * 100000.0, 2)}
                for sec, cost in sector_breakdown.items()
            ],
            "selected_vs_rejected": [
                {"name": "Selected", "count": len(selected), "cost_lakhs": total_cost_lakhs},
                {"name": "Rejected", "count": len(rejected), "cost_lakhs": rejected_cost_lakhs},
            ],
            "budget_breakdown": [
                {"name": "Allocated Budget", "value_lakhs": total_cost_lakhs, "value_inr": total_cost_inr},
                {"name": "Remaining Budget", "value_lakhs": remaining_budget_lakhs, "value_inr": remaining_budget_inr},
            ],
            "beneficiaries_by_sector": [
                {"sector": sec, "beneficiaries": count}
                for sec, count in beneficiaries_by_sector.items()
            ],
        }

        # Build legacy village allocations
        allocations: List[VillageAllocation] = []
        for p in selected:
            if p.get("village_id") is None:
                continue
            allocations.append(
                VillageAllocation(
                    village_id=p.get("village_id", 1),
                    village_code=f"V{int(p['village_id']):04d}",
                    village_name=p.get("village_name", "Nagpur Village"),
                    taluka_name=p.get("taluka", "Nagpur Rural"),
                    population=p.get("estimated_beneficiaries", 1000),
                    priority_score=p.get("priority_score", 50.0),
                    allocated_budget_lakhs=p.get("estimated_cost", 10.0),
                    recommended_interventions=[p.get("name", "Rural Development")],
                    expected_score_improvement=round(p.get("expected_impact", 75.0) * 0.25, 2),
                    benefit_cost_ratio=p.get("benefit_cost_ratio", 2.0),
                )
            )

        result_id = None
        # Database persistence
        if db is not None and req.save_to_db:
            try:
                opt_record = OptimizationResult(
                    run_id=run_id,
                    solver_name="Google OR-Tools CBC/SCIP",
                    total_budget=budget_lakhs,
                    budget_spent=total_cost_lakhs,
                    remaining_budget=remaining_budget_lakhs,
                    budget_utilization_pct=budget_utilization,
                    projects_selected_count=len(selected),
                    villages_impacted_count=len({p.get("village_id") for p in selected if p.get("village_id")}),
                    total_roi_score=objective_value,
                    selected_projects_json=json.dumps(selected),
                    rejected_projects_json=json.dumps(rejected),
                    sector_breakdown_json=json.dumps(sector_breakdown),
                    status=solver_status,
                    execution_time_ms=execution_time_ms,
                    created_at=datetime.utcnow(),
                )
                db.add(opt_record)
                db.flush()  # to populate opt_record.id

                # Save selected projects junction records
                for rank, p in enumerate(selected, start=1):
                    p_id = p.get("id")
                    if p_id and req.projects is None:
                        # Verify project exists in DB
                        exists = db.query(Project).filter(Project.id == p_id).first()
                        if exists:
                            junc = OptimizationSelectedProject(
                                optimization_result_id=opt_record.id,
                                project_id=p_id,
                                allocated_cost=float(p.get("estimated_cost", 0.0)),
                                benefit_score=float(p.get("calculated_benefit", 0.0)),
                                selection_rank=rank,
                            )
                            db.add(junc)

                db.commit()
                result_id = opt_record.id
            except Exception as e:
                db.rollback()
                logger.exception("Failed to persist optimization result to database")
                raise RuntimeError("Could not save optimization result") from e

        return {
            "result_id": result_id,
            "run_id": run_id,
            "solver_status": solver_status,
            "optimization_status": solver_status,

            "available_budget": budget_inr,
            "available_budget_lakhs": budget_lakhs,
            "total_allocated_budget": total_cost_inr,
            "total_cost": total_cost_lakhs,
            "remaining_budget": remaining_budget_inr,
            "remaining_budget_lakhs": remaining_budget_lakhs,
            "budget_utilization_pct": budget_utilization,

            "total_selected_projects": len(selected),
            "total_rejected_projects": len(rejected),
            "total_expected_beneficiaries": total_beneficiaries,
            "estimated_beneficiaries": total_beneficiaries,
            "total_estimated_benefit": objective_value,
            "objective_value": objective_value,

            "selected_projects": selected,
            "rejected_projects": rejected,
            "sector_breakdown": sector_breakdown,
            "charts_data": charts_data,

            # Compatibility
            "total_budget_lakhs": budget_lakhs,
            "total_allocated_lakhs": total_cost_lakhs,
            "taluka_filter": req.taluka_filter or "All",
            "villages_funded_count": len({p.get("village_id") for p in selected if p.get("village_id")}),
            "total_beneficiaries": total_beneficiaries,
            "overall_district_impact_score": objective_value,
            "allocations": [a.model_dump() for a in allocations],
            "execution_time_ms": execution_time_ms,
            "selected_count": len(selected),
            "rejected_count": len(rejected),
            "status": solver_status,
        }


ortools_optimizer = ORToolsServiceWrapper()