import pytest
import math
import numpy as np
from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)

def test_get_explanation_by_id_and_additivity():
    """
    Verify GET /api/explanations/{prediction_id} and mathematical additivity:
    final_model_output = base_value + sum(feature_contributions).
    """
    response = client.get("/api/explanations/1")
    assert response.status_code == 200
    data = response.json()

    assert "village_id" in data
    assert "village_name" in data
    assert "base_value" in data
    assert "final_model_output" in data
    assert "feature_contributions" in data
    assert "positive_contributions" in data
    assert "negative_contributions" in data
    assert "waterfall_data" in data
    assert "explanation_summary" in data

    base_val = data["base_value"]
    final_output = data["final_model_output"]
    contributions = data["feature_contributions"]

    # Sum of SHAP values
    shap_sum = sum(contributions.values())
    reconstructed = base_val + shap_sum

    # Must match within float rounding tolerance (< 0.05 points)
    assert abs(final_output - reconstructed) < 0.05, f"Additivity failure: {final_output} vs {reconstructed}"

def test_positive_and_negative_contributions():
    """Verify that positive contributions are > 0 and negative contributions are < 0."""
    response = client.get("/api/explanations/1")
    assert response.status_code == 200
    data = response.json()

    pos = data["positive_contributions"]
    neg = data["negative_contributions"]

    for item in pos:
        assert item["shap_value"] > 0
        assert "feature" in item
        assert "label" in item
        assert "sector" in item
        assert "actual_value" in item

    for item in neg:
        assert item["shap_value"] < 0
        assert "feature" in item
        assert "label" in item
        assert "sector" in item

def test_waterfall_data_structure():
    """Verify that waterfall steps begin at baseline and terminate at final output."""
    response = client.get("/api/explanations/1")
    assert response.status_code == 200
    data = response.json()
    steps = data["waterfall_data"]

    assert len(steps) >= 3
    # Step 0 is Base
    assert steps[0]["type"] == "base"
    assert abs(steps[0]["cumulative"] - data["base_value"]) < 0.05

    # Final step is Total
    assert steps[-1]["type"] == "total"
    assert abs(steps[-1]["cumulative"] - data["final_model_output"]) < 0.05

def test_explanation_summary_text():
    """Verify understandable narrative explanation generated from real SHAP attributions."""
    response = client.get("/api/explanations/1")
    assert response.status_code == 200
    data = response.json()

    summary = data["explanation_summary"]
    assert isinstance(summary, str)
    assert len(summary) > 40
    assert data["village_name"] in summary
    assert "baseline" in summary.lower() or "priority" in summary.lower()

def test_global_shap_feature_importance():
    """Verify GET /api/explanations/global district-wide systemic bottlenecks."""
    response = client.get("/api/explanations/global")
    assert response.status_code == 200
    data = response.json()

    assert data["district"] == "Nagpur"
    assert data["sample_size"] > 0
    assert "global_importance_ranking" in data

    ranking = data["global_importance_ranking"]
    assert len(ranking) >= 10
    top_feature = ranking[0]
    assert "feature" in top_feature
    assert "mean_abs_shap" in top_feature
    assert top_feature["mean_abs_shap"] > 0.0

def test_explainability_compatibility_routes():
    """Verify backward compatibility on /api/explainability/*."""
    res_village = client.get("/api/explainability/village/1")
    assert res_village.status_code == 200
    assert res_village.json()["village_id"] == 1

    res_global = client.get("/api/explainability/global")
    assert res_global.status_code == 200
    assert res_global.json()["district"] == "Nagpur"
