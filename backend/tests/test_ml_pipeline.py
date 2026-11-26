"""
Unit and integration tests for XGBoost development priority prediction pipeline.
Tests POST /api/ml/predict, GET /api/ml/metrics, sector-wise priority inference,
and integration with real Nagpur rural census dataset.
"""

import pytest
import pandas as pd
from fastapi.testclient import TestClient

from backend.app.main import app
from ml_models.predict_priority import predict_village_priorities, SECTORS

client = TestClient(app)


def test_ml_predict_custom_payload():
    """Tests POST /api/ml/predict with custom feature package."""
    payload = {
        "population_total": 3200,
        "households": 650,
        "literacy_rate": 74.5,
        "sc_population": 480,
        "st_population": 310,
        "drinking_water": 1,
        "tap_water_treated": 0,
        "tap_water_untreated": 1,
        "covered_well": 0,
        "hand_pump": 1,
        "tube_well": 0,
        "primary_schools_count": 1,
        "middle_schools_count": 0,
        "secondary_schools_count": 0,
        "primary_health_centres": 0,
        "primary_health_sub_centres": 0,
        "community_health_centres": 0,
        "dispensaries": 0,
        "hospitals": 0,
        "electricity": 1,
        "electricity_domestic_hours": 14,
        "electricity_agricultural": 0,
        "sanitation": 1,
        "drainage_closed": 0,
        "drainage_open": 1,
        "road_connectivity": 1,
        "pucca_road": 0,
        "public_bus_service": 0,
    }
    response = client.post("/api/ml/predict", json=payload)
    assert response.status_code == 200, response.text
    data = response.json()

    # Core assertions
    assert "predicted_priority_score" in data
    assert 0.0 <= data["predicted_priority_score"] <= 100.0
    assert data["priority_category"] in ["Critical", "High", "Medium", "Low"]
    assert "model_version" in data
    assert "prediction_timestamp" in data

    # Sector priority scores
    assert "sector_priority_scores" in data
    sector_scores = data["sector_priority_scores"]
    for s in ["water", "roads", "education", "healthcare", "sanitation", "electricity"]:
        assert s in sector_scores
        assert 0.0 <= sector_scores[s] <= 100.0

    assert "sector_categories" in data
    for s in ["water", "roads", "education", "healthcare", "sanitation", "electricity"]:
        assert s in data["sector_categories"]
        assert data["sector_categories"][s] in ["Critical", "High", "Medium", "Low"]


def test_ml_predict_by_village_id():
    """Tests POST /api/ml/predict by referencing existing village_id in database."""
    payload = {"village_id": 1}
    response = client.post("/api/ml/predict", json=payload)
    assert response.status_code == 200, response.text
    data = response.json()

    assert data["village_id"] == 1
    assert data["village_name"] is not None
    assert 0.0 <= data["predicted_priority_score"] <= 100.0
    assert len(data["sector_priority_scores"]) == 6


def test_ml_metrics_endpoint():
    """Tests GET /api/ml/metrics returns authentic evaluation report."""
    response = client.get("/api/ml/metrics")
    assert response.status_code == 200, response.text
    data = response.json()

    assert "XGBoost" in data["model_name"]
    assert data["r2_score"] > 0.85
    assert data["mae"] > 0.0
    assert data["rmse"] > 0.0
    assert data["training_samples"] > 1000
    assert data["test_samples"] > 300
    assert len(data["feature_importances"]) > 10

    # Baseline comparison assertions (Rule 8)
    assert "baseline_comparison" in data
    baseline = data["baseline_comparison"]
    assert "dummy_mean" in baseline
    assert "ridge_linear" in baseline
    assert "xgboost" in baseline
    assert baseline["rmse_improvement_over_dummy_pct"] > 50.0

    # Sector metrics assertions
    assert "sector_metrics" in data
    for sec in ["water", "roads", "education", "healthcare", "sanitation", "electricity"]:
        assert sec in data["sector_metrics"]
        assert data["sector_metrics"][sec]["r2_score"] > 0.85


def test_predict_priority_on_authentic_csv_records():
    """Loads random real Nagpur rural records from CSV and verifies ML inference output."""
    df = pd.read_csv("datasets/processed/nagpur_villages.csv")
    sample_records = df.sample(n=5, random_state=42).to_dict(orient="records")

    for rec in sample_records:
        result = predict_village_priorities(rec)
        assert 0.0 <= result["predicted_priority_score"] <= 100.0
        assert result["priority_category"] in ["Critical", "High", "Medium", "Low"]
        assert len(result["sector_priority_scores"]) == 6
        assert len(result["sector_categories"]) == 6
