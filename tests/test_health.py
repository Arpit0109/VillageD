import pytest
from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)

def test_health_check_endpoint():
    """
    Verifies Phase 1 Health Check requirement:
    Backend starts, /api/health responds with 200 OK and valid JSON metadata.
    """
    response = client.get("/api/health")
    assert response.status_code == 200
    
    data = response.json()
    assert data["status"] == "HEALTHY"
    assert "Explainable AI-Based Village Development Planning" in data["project"]
    assert data["district"] == "Nagpur"
    assert data["state"] == "Maharashtra"
    assert data["talukas_covered"] == 13

def test_root_endpoint():
    """
    Verifies root endpoint redirect / information response.
    """
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "docs_url" in data
    assert data["health_check"] == "/api/health"
