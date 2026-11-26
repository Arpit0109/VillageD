import io
import pytest
import openpyxl
from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)


def test_generate_report_json():
    """
    Test POST /api/reports/generate returning full structured JSON report
    with all 11 required dimensions and data integrity verifications.
    """
    payload = {
        "village_id": 1,
        "sector": "Water",
        "time_period": "FY 2024-25",
        "budget_scenario": "₹50 Lakh Baseline",
        "include_shap": True,
        "include_gis": True,
        "include_scenario_comparison": True,
        "format": "json"
    }
    response = client.post("/api/reports/generate", json=payload)
    assert response.status_code == 200
    data = response.json()

    # Verify Report Header & Metadata
    assert "report_id" in data
    assert "report_title" in data
    assert "generation_date" in data
    assert data["census_data_year"] == 2011
    assert "data_source_information" in data
    assert "model_versions" in data
    assert "assumptions_and_limitations" in data

    # 1. Village Profile
    assert "village_profile" in data
    vp = data["village_profile"]
    assert vp["village_name"] is not None
    assert vp["district"] == "Nagpur"
    assert vp["state"] == "Maharashtra"
    assert vp["is_rural"] is True

    # 2. Population Details
    assert "population_details" in data
    pop = data["population_details"]
    assert pop["total_population"] > 0
    assert pop["households_count"] > 0
    assert pop["literacy_rate_pct"] > 0.0

    # 3. Amenities Status
    assert "amenities_status" in data
    am = data["amenities_status"]
    assert "tap_water_coverage_pct" in am
    assert "pucca_road_access" in am
    assert "electricity_domestic_hrs" in am

    # 4. Complaint Summary
    assert "complaint_summary" in data
    cmp = data["complaint_summary"]
    assert "total_grievances_recorded" in cmp
    assert "category_distribution" in cmp

    # 5. AI Priority Predictions
    assert "ai_priority_predictions" in data
    ai = data["ai_priority_predictions"]
    assert 0.0 <= ai["overall_priority_score"] <= 100.0
    assert ai["priority_category"] in ["Critical", "High", "Medium", "Low"]
    assert "sector_priority_scores" in ai

    # 6. SHAP Explanations
    assert "shap_explanations" in data
    shap = data["shap_explanations"]
    assert "base_value" in shap
    assert "positive_drivers_of_deprivation" in shap
    assert "protective_factors" in shap
    assert "narrative_explanation" in shap

    # 7. GIS Hotspot Summary
    assert "gis_hotspot_summary" in data
    gis = data["gis_hotspot_summary"]
    assert "coordinates" in gis
    assert 20.45 <= gis["coordinates"]["latitude"] <= 21.85
    assert 78.20 <= gis["coordinates"]["longitude"] <= 79.75

    # 8. Recommended Development Projects
    assert "recommended_development_projects" in data
    assert len(data["recommended_development_projects"]) > 0
    first_proj = data["recommended_development_projects"][0]
    assert "project_name" in first_proj
    assert "sector" in first_proj
    assert first_proj["estimated_cost_lakhs"] > 0.0

    # 9. Budget Allocation
    assert "budget_allocation" in data
    alloc = data["budget_allocation"]
    assert alloc["allocated_expenditure_lakhs"] <= alloc["budget_ceiling_lakhs"]
    assert "sanctioned_projects" in alloc

    # 10. Expected Beneficiaries
    assert "expected_beneficiaries" in data
    ben = data["expected_beneficiaries"]
    assert ben["total_estimated_beneficiaries_served"] > 0

    # 11. Scenario Comparison
    assert "scenario_comparison" in data
    sc = data["scenario_comparison"]
    assert "Scenario ₹30 Lakh" in sc
    assert "Scenario ₹50 Lakh" in sc
    assert "Scenario ₹75 Lakh" in sc
    assert "Scenario ₹1 Crore" in sc


def test_generate_report_pdf_download():
    """
    Test generating downloadable ReportLab PDF and validating PDF binary contents.
    """
    payload = {
        "village_id": 1,
        "format": "pdf"
    }
    response = client.post("/api/reports/generate", json=payload)
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert "attachment" in response.headers.get("content-disposition", "")
    assert response.content.startswith(b"%PDF-")
    assert len(response.content) > 2000  # Multi-page complete report


def test_generate_report_excel_download():
    """
    Test generating downloadable OpenPyXL Excel and verifying workbook tabs and contents.
    """
    payload = {
        "village_id": 1,
        "format": "excel"
    }
    response = client.post("/api/reports/generate", json=payload)
    assert response.status_code == 200
    assert "spreadsheetml" in response.headers["content-type"]
    assert "attachment" in response.headers.get("content-disposition", "")

    # Validate workbook structure using openpyxl
    wb = openpyxl.load_workbook(io.BytesIO(response.content))
    expected_sheets = [
        "Profile & Demographics",
        "Amenities Audit",
        "AI Priority & SHAP",
        "Recommended Projects",
        "Scenario Comparison"
    ]
    for s_name in expected_sheets:
        assert s_name in wb.sheetnames

    # Check cell values
    ws1 = wb["Profile & Demographics"]
    assert "Nagpur Rural" in str(ws1["A1"].value) or "Planning" in str(ws1["A1"].value)


def test_get_reports_list_and_details_by_id():
    """
    Test GET /api/reports and GET /api/reports/{report_id}.
    """
    # 1. Generate a report first
    gen_res = client.post("/api/reports/generate", json={"village_id": 2, "format": "json"})
    assert gen_res.status_code == 200
    report_id = gen_res.json()["report_id"]

    # 2. Verify in list
    list_res = client.get("/api/reports")
    assert list_res.status_code == 200
    reports = list_res.json()
    assert any(r["report_id"] == report_id for r in reports)

    # 3. Retrieve single report by ID
    get_res = client.get(f"/api/reports/{report_id}")
    assert get_res.status_code == 200
    detail = get_res.json()
    assert detail["report_id"] == report_id
    assert "village_profile" in detail
    assert "ai_priority_predictions" in detail

    # 4. Test download endpoints
    pdf_res = client.get(f"/api/reports/{report_id}/pdf")
    assert pdf_res.status_code == 200
    assert pdf_res.content.startswith(b"%PDF-")

    excel_res = client.get(f"/api/reports/{report_id}/excel")
    assert excel_res.status_code == 200
    assert "spreadsheetml" in excel_res.headers["content-type"]


def test_get_report_404_not_found():
    """Test 404 response for non-existent report."""
    response = client.get("/api/reports/999999")
    assert response.status_code == 404
