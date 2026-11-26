import pytest
from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)


def test_health_check():
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "HEALTHY"
    assert data["district"] == "Nagpur"
    assert data["talukas_covered"] == 13
    assert data["census_villages_count"] == 1859


def test_villages_list():
    response = client.get("/api/villages")
    assert response.status_code == 200
    villages = response.json()
    assert len(villages) >= 100
    # Verify every village belongs strictly to Nagpur district and is rural
    for v in villages:
        assert v["district"] == "Nagpur"
        assert v["is_rural"] is True


def test_villages_filter_by_taluka():
    response = client.get("/api/villages?taluka=Hingna")
    assert response.status_code == 200
    villages = response.json()
    assert len(villages) > 0
    for v in villages:
        assert v["taluka_name"] == "Hingna"


def test_village_summary():
    response = client.get("/api/villages/summary")
    assert response.status_code == 200
    summary = response.json()
    assert summary["total_villages"] == 1859
    assert summary["total_rural_population"] > 1000000
    assert summary["talukas_covered"] == 13
    assert 0 <= summary["avg_priority_score"] <= 100


def test_talukas_list():
    response = client.get("/api/villages/talukas")
    assert response.status_code == 200
    talukas = response.json()
    assert len(talukas) == 13
    taluka_names = [t["taluka_name"] for t in talukas]
    assert "Nagpur (Rural)" in taluka_names
    assert "Katol" in taluka_names
    assert "Ramtek" in taluka_names


def test_village_by_id():
    response = client.get("/api/villages/1")
    assert response.status_code == 200
    village = response.json()
    assert village["id"] == 1
    assert village["district"] == "Nagpur"
    assert "demographics" in village
    assert "amenities" in village
    assert village["demographics"]["population_total"] > 0


def test_village_demographics():
    response = client.get("/api/villages/1/demographics")
    assert response.status_code == 200
    demo = response.json()
    assert demo["village_id"] == 1
    assert "literacy_rate" in demo
    assert "male_population" in demo
    assert "female_population" in demo
    assert demo["population_total"] == demo["male_population"] + demo["female_population"]


def test_village_amenities():
    response = client.get("/api/villages/1/amenities")
    assert response.status_code == 200
    amenities = response.json()
    assert amenities["village_id"] == 1
    assert "drinking_water" in amenities
    assert "electricity" in amenities
    assert "sanitation" in amenities
    assert amenities["drinking_water"] in [0, 1]


def test_village_pagination_and_search():
    # Paginated query
    response = client.get("/api/villages?page=2&limit=20&paginated=true")
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data
    assert data["total"] == 1859
    assert data["page"] == 2
    assert len(data["items"]) == 20

    # Search query
    search_resp = client.get("/api/villages?search=Khargad")
    assert search_resp.status_code == 200
    search_data = search_resp.json()
    assert len(search_data) >= 1
    assert "Khargad" in search_data[0]["village_name"]


def test_village_priority_tier_filter_and_sort():
    # 1. Filter by Priority Tier
    for tier in ["Critical", "High", "Medium", "Low"]:
        resp = client.get(f"/api/villages?priority={tier}&paginated=true&limit=15")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] > 0
        for item in data["items"]:
            assert item["priority_category"] == tier

    # 2. Combined Taluka + Priority Tier
    katol_resp = client.get("/api/villages?taluka=Katol&priority=Critical&paginated=true")
    assert katol_resp.status_code == 200
    k_data = katol_resp.json()
    for item in k_data["items"]:
        assert item["priority_category"] == "Critical"
        assert item["taluka_name"] == "Katol"

    # 3. Sort by predicted_priority_score desc
    sort_resp = client.get("/api/villages?sort_by=predicted_priority_score&order=desc&limit=5")
    assert sort_resp.status_code == 200
    sorted_items = sort_resp.json()
    assert len(sorted_items) == 5
    scores = [it["predicted_priority_score"] for it in sorted_items]
    assert scores == sorted(scores, reverse=True)


def test_projects_crud():
    # 1. List projects
    get_resp = client.get("/api/projects")
    assert get_resp.status_code == 200
    projects = get_resp.json()
    assert len(projects) >= 5

    # 2. Create project
    payload = {
        "village_id": 1,
        "title": "Solar Mini-Grid Installation for Primary School",
        "sector": "Electricity",
        "estimated_cost": 750000.0,
        "allocated_budget": 750000.0,
        "priority_score": 85.0,
        "status": "Approved"
    }
    post_resp = client.post("/api/projects", json=payload)
    assert post_resp.status_code == 201
    created = post_resp.json()
    assert created["title"] == payload["title"]
    assert created["village_id"] == 1
    assert created["project_code"].startswith("PRJ-NGP-ELE-")

    # 3. Retrieve created project
    proj_id = created["id"]
    detail_resp = client.get(f"/api/projects/{proj_id}")
    assert detail_resp.status_code == 200
    assert detail_resp.json()["id"] == proj_id


def test_complaints_crud():
    # 1. List complaints
    get_resp = client.get("/api/complaints")
    assert get_resp.status_code == 200
    complaints = get_resp.json()
    assert len(complaints) >= 4

    # 2. Create complaint
    payload = {
        "citizen_name": "Kavita Raut",
        "phone_number": "9823012345",
        "category": "Water",
        "raw_text": "Borewell handpump has dried up in ward 1, urgent water tanker needed.",
        "priority": "High",
        "village_id": 1
    }
    post_resp = client.post("/api/complaints", json=payload)
    assert post_resp.status_code == 201
    created = post_resp.json()
    assert created["citizen_name"] == "Kavita Raut"
    assert created["category"] == "Water"
    assert created["complaint_code"].startswith("CMP-2026-")


def test_centralized_error_handling():
    # 404 for non-existent village
    resp_404 = client.get("/api/villages/999999")
    assert resp_404.status_code == 404
    body_404 = resp_404.json()
    assert body_404["success"] is False
    assert body_404["status_code"] == 404
    assert "not found" in body_404["detail"].lower()

    # 422 for unprocessable entity (missing required fields)
    resp_422 = client.post("/api/projects", json={"title": "Incomplete"})
    assert resp_422.status_code == 422
    body_422 = resp_422.json()
    assert body_422["success"] is False
    assert body_422["status_code"] == 422

    # 404 for project with non-existent village
    bad_proj = {
        "village_id": 888888,
        "title": "Invalid Project",
        "sector": "Roads",
        "estimated_cost": 500000.0
    }
    resp_bad = client.post("/api/projects", json=bad_proj)
    assert resp_bad.status_code == 404


def test_ml_prediction_metrics():
    response = client.get("/api/prediction/metrics")
    assert response.status_code == 200
    metrics = response.json()
    assert "rmse" in metrics
    assert "r2_score" in metrics
    assert metrics["r2_score"] > 0.70
    assert metrics["rmse"] < 15.0


def test_ml_prediction_inference():
    payload = {
        "tap_water_coverage_pct": 20.0,
        "electricity_domestic_hrs": 8.0,
        "pucca_road_access": False,
        "latrine_coverage_pct": 15.0,
        "distance_to_phc_km": 18.0,
        "primary_school_count": 0,
        "literacy_rate": 55.0,
        "total_population": 850,
        "distance_to_subdistrict_hq_km": 25.0,
        "bus_service_available": False
    }
    response = client.post("/api/prediction/predict", json=payload)
    assert response.status_code == 200
    pred = response.json()
    assert "predicted_priority_score" in pred
    assert pred["predicted_priority_score"] >= 50.0
    assert pred["priority_category"] in ["High", "Critical"]


def test_shap_explainability():
    response = client.get("/api/explainability/village/1")
    assert response.status_code == 200
    data = response.json()
    assert "shap_values" in data
    assert "top_deficits" in data
    assert "base_value" in data
    assert len(data["shap_values"]) > 0


def test_budget_optimization():
    payload = {
        "total_budget_lakhs": 200.0,
        "taluka_filter": "All",
        "sector_weights": {
            "water": 0.30,
            "roads": 0.25,
            "sanitation": 0.20,
            "health": 0.15,
            "education": 0.05,
            "power": 0.05
        }
    }
    response = client.post("/api/optimization/run", json=payload)
    assert response.status_code == 200
    opt = response.json()
    assert opt["total_allocated_lakhs"] <= 200.0
    assert opt["villages_funded_count"] > 0


def test_complaint_classification():
    payload = {"text": "Drinking water pipeline has broken in ward 2, muddy water coming from handpump for three days."}
    response = client.post("/api/complaints/classify", json=payload)
    assert response.status_code == 200
    res = response.json()
    assert res["predicted_category"] in ["Water", "Water Supply"]
    assert res["confidence_score"] > 0.5


def test_gis_hotspots():
    response = client.get("/api/gis/hotspots?eps_km=15.0&min_samples=3")
    assert response.status_code == 200
    data = response.json()
    assert "hotspots" in data
    assert "clusters_found" in data


def test_reports_district_overview():
    response = client.get("/api/reports/district-overview")
    assert response.status_code == 200
    rep = response.json()
    assert rep["administrative_scope"]["district"] == "Nagpur"
    assert rep["administrative_scope"]["rural_talukas_count"] == 13
