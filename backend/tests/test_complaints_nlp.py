import pytest
from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)

def test_ml_classify_english():
    """Verify English grievance classification into Water sector."""
    payload = {
        "text": "The main drinking water borewell pump has broken down and women walk 2km for water.",
        "confidence_threshold": 0.50
    }
    response = client.post("/api/ml/classify", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["predicted_category"] == "Water"
    assert data["confidence"] >= 0.50
    assert data["requires_manual_review"] is False
    assert "probabilities" in data
    assert len(data["probabilities"]) == 6

def test_ml_classify_marathi():
    """Verify authentic Marathi Devanagari grievance classification into Roads sector."""
    payload = {
        "text": "गावाला जोडणारा मुख्य डांबरी रस्ता पूर्ण उखडला असून जागोजागी मोठे खड्डे पडले आहेत.",
        "confidence_threshold": 0.50
    }
    response = client.post("/api/ml/classify", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["predicted_category"] == "Roads"
    assert data["language"] == "mr"
    assert data["confidence"] >= 0.50
    assert data["requires_manual_review"] is False

def test_ml_classify_hindi():
    """Verify authentic Hindi Devanagari grievance classification into Electricity sector."""
    payload = {
        "text": "गांव का ट्रांसफार्मर फुक गया है और पूरा गांव पिछले तीन दिनों से घने अंधेरे में डूबा है।",
        "confidence_threshold": 0.50
    }
    response = client.post("/api/ml/classify", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["predicted_category"] == "Electricity"
    assert data["language"] == "hi"
    assert data["confidence"] >= 0.50
    assert data["requires_manual_review"] is False

def test_ml_classify_low_confidence_flagged():
    """Verify that ambiguous/general inquiries receive low confidence and are flagged for review."""
    payload = {
        "text": "आमच्या अर्जाचे काय झाले कृपया सांगा काहीच माहिती नाही.",
        "confidence_threshold": 0.50
    }
    response = client.post("/api/ml/classify", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["confidence"] < 0.50
    assert data["requires_manual_review"] is True
    assert "Uncertain" in data["status"] or "Review" in data["status"]

def test_complaints_classify_compatibility_endpoint():
    """Verify compatibility endpoint /api/complaints/classify."""
    payload = {
        "text": "Primary Health Centre doctor absent during night emergency and no antivenom."
    }
    response = client.post("/api/complaints/classify", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["predicted_category"] == "Healthcare"
    assert data["urgency_level"] in ["High", "Medium"]
    assert "suggested_department" in data

def test_submit_complaint_and_override():
    """Test full complaint submission lifecycle with DB storage and officer manual override."""
    # 1. Submit complaint
    submit_payload = {
        "village_name": "Besa",
        "taluka_name": "Nagpur Rural",
        "citizen_name": "Sunil Deshmukh",
        "raw_text": "गावातील उघडी गटारे तुंबली असून सांडपाणी थेट लोकांच्या घरांसमोर वाहत आहे.",
        "category": "Water", # Intentional test placeholder that DistilBERT should categorize into Sanitation
        "priority": "Medium"
    }
    create_res = client.post("/api/complaints", json=submit_payload)
    assert create_res.status_code == 201
    created_data = create_res.json()
    complaint_id = created_data["id"]
    assert complaint_id is not None
    assert created_data["complaint_code"].startswith("CMP-2026-")

    # 2. Officer Manual Override
    override_payload = {
        "category": "Sanitation",
        "priority": "High",
        "notes": "Verified on ground inspection by Junior Engineer."
    }
    override_res = client.patch(f"/api/complaints/{complaint_id}/override", json=override_payload)
    assert override_res.status_code == 200
    updated_data = override_res.json()
    assert updated_data["category"] == "Sanitation"
    assert updated_data["priority"] == "High"
    assert updated_data["confidence_score"] == 1.0

def test_complaint_model_metrics():
    """Verify that DistilBERT training metrics endpoint returns authentic evaluation stats."""
    response = client.get("/api/complaints/metrics")
    assert response.status_code == 200
    data = response.json()
    assert "model" in data or "model_architecture" in data
    assert "test_metrics" in data or "accuracy" in data
