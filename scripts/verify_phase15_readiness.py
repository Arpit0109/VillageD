"""
Phase 15 Local Execution & Verification Script
Nagpur Rural AI Village Simulator

Verifies:
1. Database connectivity and Census village count (1,859 villages)
2. Backend server initialization and health status
3. Frontend bundle build status
4. API connection and authentication flow
5. Machine Learning models (XGBoost & DistilBERT) loading and inference
6. Google OR-Tools budget optimization solver execution
7. GIS DBSCAN spatial clustering and GeoJSON generation
8. Comprehensive Report generation (JSON, PDF, and Excel)
"""

import sys
import os
import time
from datetime import datetime

# Set up project root in python path
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT_DIR)

from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.database import SessionLocal
from backend.app.models.village import Village
from backend.app.services.auth_service import auth_service, DEFAULT_ADMIN_PWD, DEFAULT_OFFICER_PWD
from ml_models.predict_priority import get_predictor
from backend.app.services.distilbert_service import distilbert_service
from optimization.budget_optimizer import BudgetOptimizer
from backend.app.services.gis_service import gis_service
from backend.app.services.report_service import report_service
from backend.app.schemas.report import ReportGenerateRequest

client = TestClient(app)


def print_step(num: int, title: str):
    print(f"\n[{num}/8] VERIFYING: {title}...")


def main():
    print("=" * 75)
    print("NAGPUR RURAL AI VILLAGE SIMULATOR - PHASE 15 VERIFICATION SUITE")
    print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("Geographical Scope: 13 Rural Talukas of Nagpur District, Maharashtra, India")
    print("=" * 75)

    all_passed = True
    results = {}

    # 1. Database Starts & Connects
    print_step(1, "Database Connectivity & Rural Village Directory")
    t0 = time.time()
    db = SessionLocal()
    try:
        count = db.query(Village).filter(Village.district == "Nagpur", Village.is_rural == True).count()
        assert count >= 1800, f"Expected >= 1800 villages, found {count}"
        print(f"    Database connected successfully.")
        print(f"    Loaded {count} authentic Census 2011 rural villages across 13 talukas.")
        results["1_database"] = f"PASS ({count} rural villages in {time.time()-t0:.2f}s)"
    except Exception as e:
        print(f"    FAILED: {e}")
        results["1_database"] = f"FAIL ({e})"
        all_passed = False
    finally:
        db.close()

    # 2. Backend Starts
    print_step(2, "Backend Initialization & Health Endpoint")
    t0 = time.time()
    try:
        res = client.get("/api/health")
        assert res.status_code == 200, f"Health check failed: {res.text}"
        data = res.json()
        assert data["status"] == "HEALTHY"
        assert data["district"] == "Nagpur"
        print(f"    Backend running. Health: {data['status']}")
        print(f"    Project: {data['project']}")
        results["2_backend"] = f"PASS (Status 200 in {time.time()-t0:.2f}s)"
    except Exception as e:
        print(f"    FAILED: {e}")
        results["2_backend"] = f"FAIL ({e})"
        all_passed = False

    # 3. Frontend Starts / Production Bundle
    print_step(3, "Frontend Production Assets & Entrypoint")
    t0 = time.time()
    try:
        dist_html = os.path.join(ROOT_DIR, "frontend", "dist", "index.html")
        assert os.path.exists(dist_html), "frontend/dist/index.html not found. Run npm run build."
        size_kb = os.path.getsize(dist_html) / 1024
        print(f"    Production build verified at frontend/dist/ (index.html: {size_kb:.2f} KB)")
        results["3_frontend"] = f"PASS (Vite production bundle ready in {time.time()-t0:.2f}s)"
    except Exception as e:
        print(f"    FAILED: {e}")
        results["3_frontend"] = f"FAIL ({e})"
        all_passed = False

    # 4. API Connection & Authenticated Workflows
    print_step(4, "API Connections & Role-Based Authentication")
    t0 = time.time()
    try:
        login_res = client.post("/api/auth/login", json={
            "username_or_email": "admin@nagpur.gov.in",
            "password": DEFAULT_ADMIN_PWD
        })
        assert login_res.status_code == 200, f"Login failed: {login_res.text}"
        token = login_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        me_res = client.get("/api/auth/me", headers=headers)
        assert me_res.status_code == 200
        assert me_res.json()["role"] == "Administrator"

        summary_res = client.get("/api/villages/summary")
        assert summary_res.status_code == 200
        print(f"    JWT auth successful for {me_res.json()['email']} (Role: {me_res.json()['role']})")
        print(f"    Village summary retrieved: {summary_res.json()['total_villages']} villages.")
        results["4_api_connection"] = f"PASS (Auth & summary verified in {time.time()-t0:.2f}s)"
    except Exception as e:
        print(f"    FAILED: {e}")
        results["4_api_connection"] = f"FAIL ({e})"
        all_passed = False

    # 5. ML Models Loading & Prediction
    print_step(5, "ML Engines (XGBoost Regressor & DistilBERT NLP)")
    t0 = time.time()
    try:
        # XGBoost
        predictor = get_predictor()
        sample_pred = predictor.predict({
            "population_total": 2100,
            "households": 420,
            "drinking_water": 0,
            "tap_water_treated": 0,
            "sanitation": 0,
            "pucca_road": 0
        })
        score = sample_pred["predicted_priority_score"]
        assert 5.0 <= score <= 95.0

        # DistilBERT
        nlp_res = distilbert_service.classify_text("गावातील पिण्याच्या पाण्याची विहीर कोरडी पडली असून तात्काळ टँकर सुरू करावा.")
        assert nlp_res["predicted_category"] == "Water"

        print(f"    XGBoost loaded: Predicted priority score {score} ({sample_pred['priority_category']})")
        print(f"    DistilBERT loaded: Categorized Marathi grievance -> {nlp_res['predicted_category']} (Conf: {nlp_res['confidence_score']})")
        results["5_ml_models"] = f"PASS (XGBoost & DistilBERT operational in {time.time()-t0:.2f}s)"
    except Exception as e:
        print(f"    FAILED: {e}")
        results["5_ml_models"] = f"FAIL ({e})"
        all_passed = False

    # 6. Google OR-Tools Optimization Executes
    print_step(6, "Google OR-Tools Mathematical Optimization (Knapsack MIP)")
    t0 = time.time()
    try:
        optimizer = BudgetOptimizer()
        opt_res = optimizer.optimize(budget_lakhs=75.0, enforce_dependencies=True)
        assert opt_res["solver_status"] in ["OPTIMAL", "FEASIBLE"]
        assert 0.0 < opt_res["total_cost"] <= 75.0
        assert len(opt_res["selected_projects"]) > 0

        print(f"    OR-Tools Solver Status: {opt_res['solver_status']}")
        print(f"    Allocated: ₹{opt_res['total_cost']:.2f}L of ₹75.0L budget across {len(opt_res['selected_projects'])} selected projects.")
        print(f"    Estimated Beneficiaries: {opt_res['estimated_beneficiaries']:,} citizens.")
        results["6_optimization"] = f"PASS (MIP solved in {time.time()-t0:.2f}s)"
    except Exception as e:
        print(f"    FAILED: {e}")
        results["6_optimization"] = f"FAIL ({e})"
        all_passed = False

    # 7. GIS Hotspot Clustering (DBSCAN & GeoJSON)
    print_step(7, "GIS & Spatial DBSCAN Hotspot Detection")
    t0 = time.time()
    db = SessionLocal()
    try:
        hotspots = gis_service.detect_hotspots(db=db, eps_km=10.0, min_samples=3)
        geojson = hotspots.get("geojson", {})
        assert geojson.get("type") == "FeatureCollection"
        clusters = hotspots.get("clusters", [])

        print(f"    Detected {len(clusters)} spatial grievance hotspot clusters.")
        print(f"    GeoJSON FeatureCollection valid with {len(geojson.get('features', []))} features.")
        results["7_gis_hotspots"] = f"PASS ({len(clusters)} clusters detected in {time.time()-t0:.2f}s)"
    except Exception as e:
        print(f"    FAILED: {e}")
        results["7_gis_hotspots"] = f"FAIL ({e})"
        all_passed = False
    finally:
        db.close()

    # 8. Reports Generate Successfully (JSON, PDF, Excel)
    print_step(8, "Government Planning Reports (JSON, PDF, and Excel)")
    t0 = time.time()
    db = SessionLocal()
    try:
        req = ReportGenerateRequest(
            village_id=1,
            sector="Water",
            time_period="FY 2024-25",
            budget_scenario="₹50 Lakh Baseline",
            format="json"
        )
        report_out = report_service.generate_and_save_report(db, req)
        assert "report_data" in report_out
        assert len(report_out.get("pdf_bytes", b"")) > 1000
        assert len(report_out.get("excel_bytes", b"")) > 1000

        pdf_size_kb = len(report_out["pdf_bytes"]) / 1024
        xlsx_size_kb = len(report_out["excel_bytes"]) / 1024

        print(f"    Generated Multi-Tab Report: {report_out['report_data']['report_title']}")
        print(f"    PDF Report generated: {report_out['pdf_filename']} ({pdf_size_kb:.2f} KB)")
        print(f"    Excel Report generated: {report_out['excel_filename']} ({xlsx_size_kb:.2f} KB)")
        results["8_reports"] = f"PASS (JSON, PDF, XLSX compiled in {time.time()-t0:.2f}s)"
    except Exception as e:
        print(f"    FAILED: {e}")
        results["8_reports"] = f"FAIL ({e})"
        all_passed = False
    finally:
        db.close()

    # Final Summary Matrix
    print("\n" + "=" * 75)
    print("PHASE 15 VERIFICATION RESULTS SUMMARY")
    print("=" * 75)
    for k, v in results.items():
        print(f"  {k:<25} : {v}")
    print("=" * 75)
    if all_passed:
        print(">>> ALL 8 CORE CAPABILITIES FULLY VERIFIED AND OPERATIONAL <<<")
    else:
        print(">>> SOME VERIFICATION CHECKS FAILED <<<")
        sys.exit(1)


if __name__ == "__main__":
    main()
