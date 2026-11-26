from fastapi import APIRouter, Depends, HTTPException, Query, Path
from sqlalchemy.orm import Session, joinedload
from typing import Dict, Any, List, Optional
import json

from backend.app.database import get_db
from backend.app.schemas.optimization import (
    OptimizationRequest,
    OptimizationResultResponse,
    SectorWeights,
)
from backend.app.models.optimization_result import OptimizationResult, OptimizationSelectedProject
from backend.app.services.ortools_service import ortools_optimizer, INTERVENTION_CATALOG
from optimization.budget_optimizer import STANDARD_PROJECT_CATALOGUE, ortools_budget_optimizer

router = APIRouter(prefix="/optimization", tags=["Budget Optimization"])


@router.post("/run", response_model=OptimizationResultResponse)
def run_budget_optimization(
    payload: OptimizationRequest,
    db: Session = Depends(get_db)
):
    """
    Run constrained optimization using Google OR-Tools binary integer programming.
    Determines optimal village development investment package maximizing social benefit
    subject to total budget, project eligibility, and prerequisite dependency constraints.
    Persists results directly to the database.
    """
    try:
        result = ortools_optimizer.optimize(db=db, req=payload)
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Optimization failed: {str(e)}")


@router.get("/results/{result_id}", response_model=OptimizationResultResponse)
def get_optimization_result_by_id(
    result_id: str = Path(..., description="Optimization result ID or Run Code"),
    db: Session = Depends(get_db)
):
    """
    Retrieve stored optimization results, selected projects, and rejected projects by result ID or run ID.
    """
    query = db.query(OptimizationResult)
    if result_id.isdigit():
        record = query.filter(OptimizationResult.id == int(result_id)).first()
    else:
        record = query.filter(OptimizationResult.run_id == result_id).first()

    if not record:
        raise HTTPException(status_code=404, detail=f"Optimization result '{result_id}' not found.")

    selected = json.loads(record.selected_projects_json or "[]")
    rejected = json.loads(record.rejected_projects_json or "[]")
    sector_breakdown = json.loads(record.sector_breakdown_json or "{}")

    budget_lakhs = float(record.total_budget or 0.0)
    spent_lakhs = float(record.budget_spent or 0.0)
    remaining_lakhs = float(record.remaining_budget or max(0.0, budget_lakhs - spent_lakhs))

    total_beneficiaries = sum(int(p.get("estimated_beneficiaries", 0)) for p in selected)

    charts_data = {
        "sector_allocation": [
            {"sector": sec, "cost_lakhs": cost, "cost_inr": round(cost * 100000.0, 2)}
            for sec, cost in sector_breakdown.items()
        ],
        "selected_vs_rejected": [
            {"name": "Selected", "count": len(selected), "cost_lakhs": spent_lakhs},
            {"name": "Rejected", "count": len(rejected), "cost_lakhs": round(sum(float(p.get("estimated_cost", 0)) for p in rejected), 2)},
        ],
        "budget_breakdown": [
            {"name": "Allocated Budget", "value_lakhs": spent_lakhs, "value_inr": round(spent_lakhs * 100000.0, 2)},
            {"name": "Remaining Budget", "value_lakhs": remaining_lakhs, "value_inr": round(remaining_lakhs * 100000.0, 2)},
        ],
        "beneficiaries_by_sector": [
            {"sector": sec, "beneficiaries": sum(int(p.get("estimated_beneficiaries", 0)) for p in selected if p.get("sector") == sec)}
            for sec in sector_breakdown.keys()
        ],
    }

    return {
        "result_id": record.id,
        "run_id": record.run_id,
        "solver_status": record.status,
        "optimization_status": record.status,
        "available_budget": round(budget_lakhs * 100000.0, 2),
        "available_budget_lakhs": budget_lakhs,
        "total_allocated_budget": round(spent_lakhs * 100000.0, 2),
        "total_cost": spent_lakhs,
        "remaining_budget": round(remaining_lakhs * 100000.0, 2),
        "remaining_budget_lakhs": remaining_lakhs,
        "budget_utilization_pct": record.budget_utilization_pct,
        "total_selected_projects": len(selected),
        "total_rejected_projects": len(rejected),
        "total_expected_beneficiaries": total_beneficiaries,
        "total_estimated_benefit": record.total_roi_score,
        "objective_value": record.total_roi_score,
        "selected_projects": selected,
        "rejected_projects": rejected,
        "sector_breakdown": sector_breakdown,
        "charts_data": charts_data,
        "execution_time_ms": record.execution_time_ms or 0.0,
        "message": f"Retrieved optimization run #{record.id}",
    }


@router.get("/results")
def list_optimization_results(
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """
    List past optimization runs stored in the database.
    """
    records = db.query(OptimizationResult).order_by(OptimizationResult.id.desc()).limit(limit).all()
    return [
        {
            "id": r.id,
            "run_id": r.run_id,
            "solver_name": r.solver_name,
            "total_budget_lakhs": r.total_budget,
            "total_budget_inr": round(r.total_budget * 100000.0, 2),
            "budget_spent_lakhs": r.budget_spent,
            "remaining_budget_lakhs": r.remaining_budget,
            "budget_utilization_pct": r.budget_utilization_pct,
            "projects_selected_count": r.projects_selected_count,
            "total_roi_score": r.total_roi_score,
            "status": r.status,
            "created_at": r.created_at,
        }
        for r in records
    ]


@router.get("/catalogue")
def get_project_catalogue(
    taluka: Optional[str] = Query(None, description="Filter projects by Nagpur taluka"),
    sector: Optional[str] = Query(None, description="Filter projects by sector"),
):
    """
    Returns candidate project catalogue with name, village, sector, cost,
    priority score, estimated beneficiaries, expected impact, eligibility and dependencies.
    """
    catalogue = ortools_budget_optimizer.get_catalogue(taluka_filter=taluka, sector_filter=sector)
    return {
        "total_projects": len(catalogue),
        "projects": catalogue,
    }


@router.get("/sectors")
def get_intervention_sectors():
    """
    Returns available developmental sectors, default weights and catalog interventions.
    """
    sectors_info = []
    for sector_key, details in INTERVENTION_CATALOG.items():
        sectors_info.append({
            "sector": sector_key,
            "title": sector_key.capitalize(),
            "intervention": details["name"],
            "base_cost_lakhs": details["base_cost_lakhs"],
            "expected_impact": details["impact_score"],
        })
    return {
        "sectors": sectors_info,
        "default_weights": {
            "Water": 0.25,
            "Roads": 0.20,
            "Sanitation": 0.18,
            "Healthcare": 0.17,
            "Education": 0.10,
            "Electricity": 0.10,
        },
    }
