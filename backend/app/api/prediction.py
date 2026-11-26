from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from typing import Dict, Any, Optional

from backend.app.database import get_db
from backend.app.models.village import Village
from backend.app.schemas.ml import (
    PredictionRequest,
    PredictionResponse,
    ModelMetricsResponse,
    SectorScoreItem,
)
from backend.app.schemas.complaint import (
    ComplaintClassificationRequest,
    ComplaintClassificationResponse,
)
from backend.app.services.xgboost_service import xgboost_service
from backend.app.services.distilbert_service import distilbert_service

router = APIRouter(prefix="/prediction", tags=["Machine Learning Prediction"])
ml_router = APIRouter(prefix="/ml", tags=["Machine Learning Pipeline"])


def _handle_prediction(payload: PredictionRequest, db: Session) -> PredictionResponse:
    """Core handler executing real-time inference using loaded XGBoost model."""
    village_name = payload.village_name or "Simulated Village"
    taluka_name = payload.taluka_name or "Nagpur Rural"
    village_id = payload.village_id

    # If village_id or village_code is supplied, preload baseline indicators
    feature_dict = payload.model_dump(exclude_unset=True)

    if village_id:
        v = db.query(Village).filter(Village.id == village_id).first()
        if v:
            village_name = v.village_name
            taluka_name = v.sub_district or v.taluka_name
            db_features = {
                "population_total": v.demographics.population_total if v.demographics else 0,
                "households": v.demographics.households if v.demographics else 0,
                "literacy_rate": v.demographics.literacy_rate if v.demographics else 0.0,
                "sc_population": v.demographics.sc_population if v.demographics else 0,
                "st_population": v.demographics.st_population if v.demographics else 0,
                "child_population_0_6": v.demographics.child_population_0_6 if v.demographics else 0,
                "drinking_water": v.amenities.drinking_water if v.amenities else 0,
                "tap_water_treated": v.amenities.tap_water_treated if v.amenities else 0,
                "tap_water_untreated": v.amenities.tap_water_untreated if v.amenities else 0,
                "covered_well": v.amenities.covered_well if v.amenities else 0,
                "hand_pump": v.amenities.hand_pump if v.amenities else 0,
                "tube_well": v.amenities.tube_well if v.amenities else 0,
                "primary_schools_count": v.amenities.primary_schools_count if v.amenities else 0,
                "middle_schools_count": v.amenities.middle_schools_count if v.amenities else 0,
                "secondary_schools_count": v.amenities.secondary_schools_count if v.amenities else 0,
                "primary_health_centres": v.amenities.primary_health_centres if v.amenities else 0,
                "primary_health_sub_centres": v.amenities.primary_health_sub_centres if v.amenities else 0,
                "community_health_centres": v.amenities.community_health_centres if v.amenities else 0,
                "dispensaries": v.amenities.dispensaries if v.amenities else 0,
                "hospitals": v.amenities.hospitals if v.amenities else 0,
                "electricity": v.amenities.electricity if v.amenities else 0,
                "electricity_domestic_hours": v.amenities.electricity_domestic_hours if v.amenities else 12,
                "electricity_agricultural": v.amenities.electricity_agricultural if v.amenities else 0,
                "sanitation": v.amenities.sanitation if v.amenities else 0,
                "drainage_closed": v.amenities.drainage_closed if v.amenities else 0,
                "drainage_open": v.amenities.drainage_open if v.amenities else 0,
                "road_connectivity": getattr(v.amenities, "road_connectivity", 0) if v.amenities else 0,
                "paved_road": getattr(v.amenities, "paved_road", 0) if v.amenities else 0,
                "all_weather_road": getattr(v.amenities, "all_weather_road", 0) if v.amenities else 0,
                "public_bus_service": getattr(v.amenities, "public_bus_service", 0) if v.amenities else 0,
                "post_office": getattr(v.amenities, "post_office", 0) if v.amenities else 0,
                "banking_facility": getattr(v.amenities, "banking_facility", 0) if v.amenities else 0,
            }
            # Overwrite defaults with existing DB indicators where not supplied in payload
            for k, val in db_features.items():
                if k not in feature_dict or feature_dict[k] is None:
                    feature_dict[k] = val

    result = xgboost_service.predict(feature_dict)

    # Format sector scores
    sector_scores = result["sector_priority_scores"]
    sector_cats = result["sector_categories"]
    breakdown = []
    for sec, score in sector_scores.items():
        breakdown.append(SectorScoreItem(
            sector=sec,
            score=score,
            category=sector_cats.get(sec, "Medium")
        ))

    return PredictionResponse(
        village_id=village_id,
        village_name=village_name,
        taluka_name=taluka_name,
        predicted_priority_score=result["predicted_priority_score"],
        priority_category=result["priority_category"],
        urgency_rank=result.get("urgency_rank"),
        model_version=result.get("model_version", "1.1.0-xgboost-nagpur"),
        prediction_timestamp=result.get("prediction_timestamp"),
        sector_priority_scores=sector_scores,
        sector_categories=sector_cats,
        sector_breakdown=breakdown,
        target_label_methodology=result.get("target_label_methodology")
    )


# --- Endpoint: POST /api/ml/predict (Phase 5) ---
@ml_router.post("/predict", response_model=PredictionResponse)
def ml_predict_village_priority(payload: PredictionRequest, db: Session = Depends(get_db)):
    """
    Supervised XGBoost inference endpoint predicting overall and sector-specific
    development priorities (0-100) across Water, Roads, Education, Healthcare, Sanitation, Electricity.
    """
    return _handle_prediction(payload, db)


@ml_router.get("/metrics", response_model=ModelMetricsResponse)
def ml_get_model_metrics():
    """Returns authentic XGBoost evaluation metrics (MAE, RMSE, R2, 5-Fold CV) and baseline comparisons."""
    metrics = xgboost_service.get_metrics()
    return ModelMetricsResponse(**metrics)


@ml_router.post("/retrain", response_model=ModelMetricsResponse)
def ml_retrain_model(db: Session = Depends(get_db)):
    """Retrains the supervised XGBoost priority model and updates database village priority cache."""
    metrics = xgboost_service.train_model(db=db)
    return ModelMetricsResponse(**metrics)


# --- Endpoint: POST /api/ml/classify (Phase 7 DistilBERT) ---
@ml_router.post("/classify", response_model=ComplaintClassificationResponse)
def ml_classify_complaint(payload: ComplaintClassificationRequest):
    """
    NLP Citizen Complaint Classification using fine-tuned DistilBERT Multilingual.
    Categorizes complaints into 6 rural sectors (Water, Roads, Education, Healthcare, Sanitation, Electricity)
    with support for English, Marathi (Devanagari), and Hindi (Devanagari).
    Low-confidence (< 0.50) complaints are automatically flagged for officer review.
    """
    text = payload.text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Text field cannot be empty.")

    threshold = payload.confidence_threshold or 0.50
    result = distilbert_service.classify_text(text, confidence_threshold=threshold)
    result["original_text"] = text
    return ComplaintClassificationResponse(**result)


# --- Compatibility Endpoints: /api/prediction/* ---
@router.post("/predict", response_model=PredictionResponse)
def predict_village_priority(payload: PredictionRequest, db: Session = Depends(get_db)):
    return _handle_prediction(payload, db)


@router.get("/metrics", response_model=ModelMetricsResponse)
def get_model_evaluation_metrics():
    metrics = xgboost_service.get_metrics()
    return ModelMetricsResponse(**metrics)


@router.post("/retrain", response_model=ModelMetricsResponse)
def retrain_model(db: Session = Depends(get_db)):
    metrics = xgboost_service.train_model(db=db)
    return ModelMetricsResponse(**metrics)
