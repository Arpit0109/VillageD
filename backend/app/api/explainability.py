from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from typing import Dict, Any, List, Optional

from backend.app.database import get_db
from backend.app.models.village import Village
from backend.app.models.priority_prediction import PriorityPrediction
from backend.app.schemas.ml import ShapExplanationResponse
from backend.app.services.shap_service import shap_service, FEATURE_LABELS

# Router 1: prefix /explainability (existing compatibility)
router = APIRouter(prefix="/explainability", tags=["Explainable AI (SHAP)"])

# Router 2: prefix /explanations (explicitly requested by prompt)
explanations_router = APIRouter(prefix="/explanations", tags=["Explainable AI (SHAP)"])


def _resolve_explanation(target_id: int, db: Session) -> dict:
    """
    Resolves explanation for either prediction_id or village_id.
    Ensures mathematical additivity and authentic SHAP values.
    """
    # 1. Check if target_id corresponds to a PriorityPrediction record
    pred = db.query(PriorityPrediction).filter(PriorityPrediction.id == target_id).first()
    if pred and pred.village_id:
        village = db.query(Village).filter(Village.id == pred.village_id).first()
        if village:
            return shap_service.explain_village(village, prediction_id=pred.id)

    # 2. Check if target_id corresponds directly to a Village ID
    village = db.query(Village).filter(Village.id == target_id).first()
    if village:
        return shap_service.explain_village(village, prediction_id=None)

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"No prediction or village found with ID {target_id} in Nagpur District."
    )


# --- Static paths declared first so FastAPI does not match 'global' as an integer ---

@explanations_router.get("/global")
@explanations_router.get("/global/insights")
def get_explanations_global_insights(db: Session = Depends(get_db)):
    """Computes and ranks global district-wide SHAP systemic bottlenecks across Nagpur rural villages."""
    return shap_service.get_global_feature_importance(db)


@explanations_router.get("/village/{village_id}", response_model=ShapExplanationResponse)
def get_village_explanation(village_id: int, db: Session = Depends(get_db)):
    """Returns SHAP feature attribution specifically by village ID."""
    return _resolve_explanation(village_id, db)


# --- Endpoint: GET /api/explanations/{prediction_id} (Phase 8 Requirement) ---
@explanations_router.get("/{prediction_id}", response_model=ShapExplanationResponse)
def get_prediction_explanation(prediction_id: int, db: Session = Depends(get_db)):
    """
    Returns authentic SHAP TreeExplainer local feature attribution for a given prediction or village.
    Shows Base Value, positive deficits, negative assets, waterfall data, and natural language summary.
    """
    return _resolve_explanation(prediction_id, db)


# --- Backward Compatibility Endpoints: /api/explainability/* ---

@router.get("/global")
def get_global_shap_insights(db: Session = Depends(get_db)):
    return shap_service.get_global_feature_importance(db)


@router.get("/village/{village_id}", response_model=ShapExplanationResponse)
def explain_village_score(village_id: int, db: Session = Depends(get_db)):
    return _resolve_explanation(village_id, db)


@router.get("/{prediction_id}", response_model=ShapExplanationResponse)
def explain_by_id(prediction_id: int, db: Session = Depends(get_db)):
    return _resolve_explanation(prediction_id, db)
