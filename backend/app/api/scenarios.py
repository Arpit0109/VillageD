from fastapi import APIRouter, Depends, HTTPException, Query, Path, Body
from sqlalchemy.orm import Session
from typing import Dict, Any, List, Optional

from backend.app.database import get_db
from backend.app.schemas.scenario import (
    ScenarioRunRequest,
    ScenarioResultResponse,
    ScenarioComparisonMatrix,
)
from backend.app.services.scenario_service import scenario_service

router = APIRouter(prefix="/scenarios", tags=["Advanced Optimization & What-If Simulator"])


@router.post("/run", response_model=ScenarioResultResponse, summary="Execute What-If Budget & Project Optimization")
def run_scenario_optimization(
    payload: ScenarioRunRequest,
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Executes actual Google OR-Tools binary integer programming budget optimization
    with custom project modifications (cost, priority score, beneficiaries, impact, eligibility).
    Saves scenario inputs, selected projects, total expenditure, remaining budget,
    and estimated beneficiaries in the database.
    """
    try:
        return scenario_service.run_scenario(db=db, req=payload)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Scenario optimization failed: {str(e)}")


@router.post("/compare", summary="Compare Custom Budget Scenarios via OR-Tools")
def compare_custom_budget_scenarios(
    payload: Dict[str, Any] = Body(default_factory=dict),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Executes Google OR-Tools optimization separately for every scenario budget specified.
    Compares: Selected Projects, Total Expenditure, Remaining Budget, Expected Beneficiaries, Total Development Benefit.
    Changing a budget executes the solver again.
    """
    try:
        budgets = payload.get("budgets", [30.0, 50.0, 75.0, 100.0])
        taluka = payload.get("taluka_filter") or payload.get("taluka") or "All"
        save_to_db = payload.get("save_to_db", False)
        return scenario_service.compare_custom_scenarios(
            db=db,
            budgets=budgets,
            taluka_filter=taluka,
            save_to_db=save_to_db
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Scenario comparison failed: {str(e)}")


@router.get("/compare/presets", response_model=ScenarioComparisonMatrix, summary="Compare Canonical Scenarios")
def compare_preset_scenarios(
    taluka: Optional[str] = Query("All", description="Taluka filter"),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Executes and compares the 4 canonical government scenarios:
    ₹30 Lakh, ₹50 Lakh, ₹75 Lakh, and ₹1 Crore.
    Returns comparison cards, marginal gains, and project selection matrix.
    Never hardcoded: runs the actual OR-Tools solver for each scenario.
    """
    try:
        return scenario_service.compare_preset_scenarios(db=db, taluka_filter=taluka or "All")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Scenario comparison failed: {str(e)}")


@router.get("", summary="Get History of Saved Scenarios")
@router.get("/", include_in_schema=False)
def list_scenarios(
    limit: int = Query(50, ge=1, le=200, description="Max scenarios to return"),
    db: Session = Depends(get_db)
) -> List[Dict[str, Any]]:
    """
    Returns list of saved optimization scenarios with expenditure, remaining budget,
    beneficiaries, and objective scores.
    """
    return scenario_service.get_all_scenarios(db=db, limit=limit)


@router.get("/{scenario_id}", summary="Get Full Scenario Details by ID")
def get_scenario_details(
    scenario_id: int = Path(..., description="Unique scenario ID"),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Returns complete outputs, selected projects, rejected projects,
    and parameter adjustments for a specific saved scenario.
    """
    scenario = scenario_service.get_scenario_by_id(db=db, scenario_id=scenario_id)
    if not scenario:
        raise HTTPException(
            status_code=404,
            detail=f"Scenario #{scenario_id} not found."
        )
    return scenario
