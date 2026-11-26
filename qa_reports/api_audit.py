import json
import math
import sqlite3
import urllib.error
import urllib.request
from pathlib import Path

BASE = "http://127.0.0.1:8000"
results = []


def call(method, path, payload=None, token=None):
    body = json.dumps(payload).encode() if payload is not None else None
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(BASE + path, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            content = response.read()
            return response.status, json.loads(content) if content else None
    except urllib.error.HTTPError as error:
        content = error.read()
        try:
            detail = json.loads(content)
        except Exception:
            detail = content.decode(errors="replace")
        return error.code, detail


def check(module, feature, passed, evidence):
    results.append({"module": module, "feature": feature, "status": "PASS" if passed else "FAILED", "evidence": evidence})


status, login = call("POST", "/api/auth/login", {
    "username_or_email": "collector@nagpur.gov.in",
    "password": "NagpurAdmin@2026!",
    "role": "Administrator",
})
admin_token = login.get("access_token") if status == 200 else None
check("Authentication", "Administrator login", status == 200 and bool(admin_token), f"HTTP {status}")

status, officer_login = call("POST", "/api/auth/login", {
    "username_or_email": "planning.officer@nagpur.gov.in",
    "password": "GovtOfficer@2026!",
    "role": "Officer",
})
officer_token = officer_login.get("access_token") if status == 200 else None
check("Authentication", "Officer login", status == 200 and bool(officer_token), f"HTTP {status}")

status, _ = call("GET", "/api/admin/users", token=officer_token)
check("RBAC", "Officer denied administrator users", status == 403, f"HTTP {status}")
status, users = call("GET", "/api/admin/users", token=admin_token)
check("RBAC", "Administrator users access", status == 200, f"HTTP {status}; users={len(users.get('items', users) if isinstance(users, dict) else users)}")
status, _ = call("GET", "/api/auth/me", token="invalid-token")
check("RBAC", "Invalid token rejected", status == 401, f"HTTP {status}")

for path, label in [
    ("/api/health", "Health"), ("/api/villages/summary", "Village summary"),
    ("/api/villages/talukas", "Talukas"), ("/api/projects/statistics", "Project statistics"),
    ("/api/complaints/metrics", "Complaint metrics"), ("/api/ml/metrics", "ML metrics"),
    ("/api/explainability/global", "Global SHAP"), ("/api/gis/geojson", "GIS GeoJSON"),
    ("/api/hotspots", "Hotspots"), ("/api/reports/district-overview", "District report"),
    ("/api/scenarios/compare/presets", "Scenario presets"), ("/api/optimization/catalogue", "Canonical catalogue"),
]:
    status, data = call("GET", path, token=admin_token)
    check("API", label, status == 200, f"GET {path}: HTTP {status}")

for budget in [0, 30, 50, 75, 100, 200]:
    status, data = call("POST", "/api/optimization/run", {"budget_lakhs": budget, "save_to_db": False}, admin_token)
    total = float(data.get("total_cost", -1)) if isinstance(data, dict) else -1
    remaining = float(data.get("remaining_budget_lakhs", -1)) if isinstance(data, dict) else -1
    valid = status == 200 and total <= budget + 1e-6 and math.isclose(total + remaining, budget, abs_tol=0.01)
    check("Optimization", f"Budget ₹{budget} lakh", valid, f"HTTP {status}; allocated={total}; remaining={remaining}")

status, filtered = call("POST", "/api/optimization/run", {
    "budget_lakhs": 200, "taluka_filter": "Bhiwapur", "sector_filter": "Water",
    "max_projects": 1, "save_to_db": False,
}, admin_token)
selected = filtered.get("selected_projects", []) if isinstance(filtered, dict) else []
scope_ok = all(p.get("taluka") == "Bhiwapur" and p.get("sector") == "Water" for p in selected) and len(selected) <= 1
check("Optimization", "Combined scope and max-project constraints", status == 200 and scope_ok, f"selected={len(selected)}")

for budget in [30, 50, 100]:
    _, opt = call("POST", "/api/optimization/run", {"budget_lakhs": budget, "save_to_db": False}, admin_token)
    status, scenario = call("POST", "/api/scenarios/run", {"budget_lakhs": budget, "save_to_db": False}, admin_token)
    scenario_valid = status == 200 and float(scenario["total_cost"]) <= budget and math.isclose(float(scenario["total_cost"]) + float(scenario["remaining_budget"]), budget, abs_tol=0.01)
    check("Scenarios", f"Budget invariant comparison ₹{budget} lakh", scenario_valid, f"database optimizer={opt['total_cost']}; canonical scenario={scenario['total_cost']}")

complaints = [
    ("Water", "The drinking water borewell pump has stopped working."),
    ("Roads", "The village road has deep potholes and buses cannot pass."),
    ("Electricity", "The transformer failed and there is no electricity."),
    ("Healthcare", "The health centre has no doctor or medicine."),
    ("Education", "The school has no teacher and classrooms are damaged."),
    ("Sanitation", "Garbage and sewage are overflowing into the street."),
    ("Roads", "गावातील मुख्य रस्ता पूर्णपणे खराब झाला आहे."),
    ("Electricity", "गांव का ट्रांसफार्मर खराब है और बिजली नहीं है।"),
]
for expected, text in complaints:
    status, prediction = call("POST", "/api/complaints/classify", {"text": text, "confidence_threshold": 0.5}, admin_token)
    actual = prediction.get("predicted_category") if isinstance(prediction, dict) else None
    check("DistilBERT", f"{expected} classification", status == 200 and actual == expected, f"predicted={actual}; confidence={prediction.get('confidence') if isinstance(prediction, dict) else None}")

db_path = Path(__file__).resolve().parents[1] / "nagpur_villages.db"
connection = sqlite3.connect(db_path)
counts = {}
for table in ["villages", "projects", "complaints", "users", "priority_predictions", "generated_reports"]:
    try:
        counts[table] = connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    except sqlite3.OperationalError as error:
        counts[table] = str(error)
connection.close()
check("Database", "SQLite village count", counts.get("villages") == 1859, json.dumps(counts))

openapi_status, openapi = call("GET", "/api/openapi.json")
operations = sum(len([method for method in methods if method in {"get", "post", "put", "patch", "delete"}]) for methods in openapi.get("paths", {}).values())
check("API", "OpenAPI inventory", openapi_status == 200 and operations > 0, f"paths={len(openapi.get('paths', {}))}; operations={operations}")

Path(__file__).with_name("api_results.json").write_text(json.dumps({"results": results, "database_counts": counts, "openapi_operations": operations}, indent=2), encoding="utf-8")
failed = [item for item in results if item["status"] == "FAILED"]
print(json.dumps({"checks": len(results), "passed": len(results) - len(failed), "failed": failed}, indent=2))
