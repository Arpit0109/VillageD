from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from typing import Dict, Any, Optional

from backend.app.database import get_db
from backend.app.services.simulation_service import simulation_service

router = APIRouter(prefix="/simulation", tags=["What-If Scenario Simulator"])

@router.post("/village")
def simulate_single_village(
    payload: Dict[str, Any] = Body(..., openapi_examples={
        "normal": {
            "summary": "Sample Village Intervention",
            "value": {
                "village_id": 1,
                "modifications": {
                    "tap_water_coverage_pct": 95.0,
                    "pucca_road_access": True,
                    "latrine_coverage_pct": 90.0
                }
            }
        }
    }),
    db: Session = Depends(get_db)
):
    """
    Simulate what-if changes on a single village's infrastructure
    and evaluate the impact on priority score in real-time.
    """
    village_id = payload.get("village_id")
    modifications = payload.get("modifications", {})
    if not village_id:
        raise HTTPException(status_code=400, detail="village_id is required.")

    try:
        return simulation_service.simulate_village_intervention(db, int(village_id), modifications)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/policy")
def simulate_policy_package(
    payload: Dict[str, Any] = Body(..., openapi_examples={
        "normal": {
            "summary": "Sample Policy Package",
            "value": {
                "taluka": "Hingna",
                "policy_type": "jal_jeevan_mission",
                "target_coverage": 90.0
            }
        }
    }),
    db: Session = Depends(get_db)
):
    """
    Simulate district/taluka wide government mission implementation
    (e.g., Jal Jeevan Mission, PMGSY Road Connectivity, Swachh Bharat).
    """
    taluka = payload.get("taluka", "All")
    policy_type = payload.get("policy_type", "jal_jeevan_mission")
    target_coverage = float(payload.get("target_coverage", 90.0))

    try:
        return simulation_service.simulate_policy_package(db, taluka, policy_type, target_coverage)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
