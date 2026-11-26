"""Replacement for the existing backend optimization API route (keep its original path)."""
from fastapi import APIRouter, Depends, HTTPException, Query, Path
from sqlalchemy.orm import Session
from typing import Optional
import json
import logging

from backend.app.database import get_db
from backend.app.schemas.optimization import OptimizationRequest, OptimizationResultResponse
from backend.app.models.optimization_result import OptimizationResult
from backend.app.services.ortools_service import ortools_optimizer, INTERVENTION_CATALOG
from optimization.budget_optimizer import ortools_budget_optimizer
from optimization.objective import DEFAULT_SECTOR_WEIGHTS

router = APIRouter(prefix="/optimization", tags=["Budget Optimization"])
logger = logging.getLogger(__name__)


@router.post("/run", response_model=OptimizationResultResponse)
def run_budget_optimization(payload: OptimizationRequest, db: Session = Depends(get_db)):
    try:
        return ortools_optimizer.optimize(db=db, req=payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Optimization failed")
        raise HTTPException(status_code=500, detail="Optimization failed. Check the backend logs for details.") from exc


@router.get("/results/{result_id}", response_model=OptimizationResultResponse)
def get_optimization_result_by_id(result_id: str = Path(..., description="Optimization result ID or Run Code"), db: Session = Depends(get_db)):
    query = db.query(OptimizationResult)
    record = (query.filter(OptimizationResult.id == int(result_id)).first() if result_id.isdigit()
              else query.filter(OptimizationResult.run_id == result_id).first())
    if not record:
        raise HTTPException(status_code=404, detail=f"Optimization result '{result_id}' not found.")
    selected = json.loads(record.selected_projects_json or "[]")
    rejected = json.loads(record.rejected_projects_json or "[]")
    sectors = json.loads(record.sector_breakdown_json or "{}")
    budget = float(record.total_budget or 0)
    spent = float(record.budget_spent or 0)
    remaining = float(record.remaining_budget if record.remaining_budget is not None else max(0, budget - spent))
    beneficiaries = sum(int(p.get("estimated_beneficiaries") or 0) for p in selected)
    benefit = float(record.total_roi_score or 0)
    charts = {
        "sector_allocation": [{"sector": sec, "cost_lakhs": cost, "cost_inr": round(cost * 100000, 2)} for sec, cost in sectors.items()],
        "selected_vs_rejected": [
            {"name": "Selected", "count": len(selected), "cost_lakhs": spent},
            {"name": "Rejected", "count": len(rejected), "cost_lakhs": round(sum(float(p.get("estimated_cost") or 0) for p in rejected), 2)},
        ],
        "budget_breakdown": [
            {"name": "Allocated Budget", "value_lakhs": spent, "value_inr": round(spent * 100000, 2)},
            {"name": "Remaining Budget", "value_lakhs": remaining, "value_inr": round(remaining * 100000, 2)},
        ],
        "beneficiaries_by_sector": [{"sector": sec, "beneficiaries": sum(int(p.get("estimated_beneficiaries") or 0) for p in selected if p.get("sector") == sec)} for sec in sectors],
    }
    return {
        "result_id": record.id, "run_id": record.run_id,
        "solver_status": record.status, "optimization_status": record.status, "status": record.status,
        "available_budget": round(budget * 100000, 2), "available_budget_lakhs": budget,
        "total_allocated_budget": round(spent * 100000, 2), "total_cost": spent,
        "remaining_budget": round(remaining * 100000, 2), "remaining_budget_lakhs": remaining,
        "budget_utilization_pct": float(record.budget_utilization_pct or 0),
        "total_selected_projects": len(selected), "total_rejected_projects": len(rejected),
        "total_expected_beneficiaries": beneficiaries, "estimated_beneficiaries": beneficiaries,
        "total_estimated_benefit": benefit, "objective_value": benefit,
        "selected_projects": selected, "rejected_projects": rejected,
        "sector_breakdown": sectors, "charts_data": charts,
        "total_budget_lakhs": budget, "total_allocated_lakhs": spent,
        "villages_funded_count": len({p.get("village_id") for p in selected if p.get("village_id") is not None}),
        "total_beneficiaries": beneficiaries, "overall_district_impact_score": benefit,
        "selected_count": len(selected), "rejected_count": len(rejected),
        "execution_time_ms": record.execution_time_ms or 0,
        "message": f"Retrieved optimization run #{record.id}",
    }


@router.get("/results")
def list_optimization_results(limit: int = Query(20, ge=1, le=100), db: Session = Depends(get_db)):
    records = db.query(OptimizationResult).order_by(OptimizationResult.id.desc()).limit(limit).all()
    return [{
        "id": r.id, "run_id": r.run_id, "solver_name": r.solver_name,
        "total_budget_lakhs": r.total_budget, "total_budget_inr": round(r.total_budget * 100000, 2),
        "budget_spent_lakhs": r.budget_spent, "remaining_budget_lakhs": r.remaining_budget,
        "budget_utilization_pct": r.budget_utilization_pct, "projects_selected_count": r.projects_selected_count,
        "total_roi_score": r.total_roi_score, "status": r.status, "created_at": r.created_at,
    } for r in records]


@router.get("/catalogue")
def get_project_catalogue(taluka: Optional[str] = Query(None), sector: Optional[str] = Query(None), db: Session = Depends(get_db)):
    catalogue = ortools_budget_optimizer.get_catalogue(taluka_filter=taluka, sector_filter=sector, db=db)
    return {"total_projects": len(catalogue), "projects": catalogue}


@router.get("/sectors")
def get_intervention_sectors():
    return {
        "sectors": [{"sector": key, "title": key.capitalize(), "intervention": details["name"],
                     "base_cost_lakhs": details["base_cost_lakhs"], "expected_impact": details["impact_score"]}
                    for key, details in INTERVENTION_CATALOG.items()],
        "default_weights": DEFAULT_SECTOR_WEIGHTS,
    }
