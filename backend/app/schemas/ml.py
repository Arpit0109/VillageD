from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any


class PredictionRequest(BaseModel):
    village_id: Optional[int] = None
    village_code: Optional[str] = None
    village_name: Optional[str] = None
    taluka_name: Optional[str] = None

    # Demographics
    population_total: Optional[int] = None
    households: Optional[int] = None
    literacy_rate: Optional[float] = None
    sc_population: Optional[int] = None
    st_population: Optional[int] = None
    child_population_0_6: Optional[int] = None

    # Water
    drinking_water: Optional[int] = None
    tap_water_treated: Optional[int] = None
    tap_water_untreated: Optional[int] = None
    covered_well: Optional[int] = None
    hand_pump: Optional[int] = None
    tube_well: Optional[int] = None

    # Education
    primary_schools_count: Optional[int] = None
    middle_schools_count: Optional[int] = None
    secondary_schools_count: Optional[int] = None

    # Healthcare
    primary_health_centres: Optional[int] = None
    primary_health_sub_centres: Optional[int] = None
    community_health_centres: Optional[int] = None
    dispensaries: Optional[int] = None
    hospitals: Optional[int] = None

    # Electricity
    electricity: Optional[int] = None
    electricity_domestic_hours: Optional[int] = None
    electricity_agricultural: Optional[int] = None

    # Sanitation
    sanitation: Optional[int] = None
    drainage_closed: Optional[int] = None
    drainage_open: Optional[int] = None

    # Roads
    road_connectivity: Optional[int] = None
    pucca_road: Optional[int] = None
    public_bus_service: Optional[int] = None

    # Backward compatibility aliases
    tap_water_coverage_pct: Optional[float] = None
    electricity_domestic_hrs: Optional[float] = None
    pucca_road_access: Optional[bool] = None
    latrine_coverage_pct: Optional[float] = None
    distance_to_phc_km: Optional[float] = None
    primary_school_count: Optional[int] = None
    total_population: Optional[int] = None
    distance_to_subdistrict_hq_km: Optional[float] = None
    bus_service_available: Optional[bool] = None


class SectorScoreItem(BaseModel):
    sector: str
    score: float
    category: str


class PredictionResponse(BaseModel):
    village_id: Optional[int] = None
    village_name: Optional[str] = "Simulated Village"
    taluka_name: Optional[str] = "Nagpur Rural"
    predicted_priority_score: float
    priority_category: str
    urgency_rank: Optional[str] = None
    model_version: str = "1.1.0-xgboost-nagpur"
    prediction_timestamp: Optional[str] = None
    sector_priority_scores: Dict[str, float] = Field(default_factory=dict)
    sector_categories: Dict[str, str] = Field(default_factory=dict)
    sector_breakdown: Optional[List[SectorScoreItem]] = None
    feature_contributions: Optional[Dict[str, float]] = None
    target_label_methodology: Optional[str] = None


class BaselineMetrics(BaseModel):
    mae: float
    rmse: float
    r2_score: float


class ModelMetricsResponse(BaseModel):
    model_name: str
    model_version: Optional[str] = "1.1.0-xgboost-nagpur"
    target_metric: str
    rmse: float
    mae: float
    r2_score: float
    training_samples: int
    test_samples: int
    feature_importances: Dict[str, float]
    trained_at: str
    evaluation: Optional[Dict[str, float]] = None
    baseline_comparison: Optional[Dict[str, Any]] = None
    sector_metrics: Optional[Dict[str, Any]] = None
    methodology_disclaimer: Optional[str] = None


class WaterfallStep(BaseModel):
    step: str
    name: str
    delta: float
    base: float
    cumulative: float
    type: str  # base, positive, negative, other, total
    sector: Optional[str] = None
    feature: Optional[str] = None


class FeatureContribution(BaseModel):
    feature: str
    label: str
    actual_value: Any
    unit: Optional[str] = ""
    shap_value: float
    sector: str
    impact: str
    description: str


class ShapExplanationResponse(BaseModel):
    prediction_id: Optional[int] = None
    village_id: int
    village_code: Optional[str] = None
    village_name: str
    taluka_name: str
    base_value: float
    final_model_output: float
    predicted_priority_score: float
    priority_category: str
    shap_values: Dict[str, float]
    feature_contributions: Dict[str, float]
    positive_contributions: List[FeatureContribution]
    negative_contributions: List[FeatureContribution]
    waterfall_data: List[WaterfallStep]
    explanation_summary: str
    plain_text_summary: Optional[str] = None
    sector_explanations: Optional[Dict[str, Any]] = None
    top_deficits: List[Dict[str, Any]]
    top_strengths: List[Dict[str, Any]]
