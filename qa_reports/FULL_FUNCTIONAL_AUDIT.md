# Full Functional Audit

**Project:** Explainable AI-Based Village Development Planning & Simulator — Nagpur District  
**Audit date:** 26 November 2026 (Asia/Calcutta)  
**Repository:** `VillageD`  
**Overall assessment:** **Ready for an academic project demonstration**, subject to the documented environment and architectural limitations below.

## Executive summary

The audit combined real Chrome automation, authenticated live HTTP calls, mathematical checks, SQLite cross-checks, the complete backend regression suite, and a Vite production build.

- Browser checks: **21 PASS, 0 FAILED** after fixes.
- Authenticated API and mathematical checks: **37 PASS, 0 FAILED**.
- Backend regression suite: **109 passed, 0 failed, 0 skipped**.
- OpenAPI inventory: **67 paths and 76 operations**.
- Frontend production build: **PASS**, 2,294 modules transformed.
- Browser runtime errors: **0**.
- Browser console errors: **0**.
- Unexpected HTTP responses during browser workflows: **0**.
- Database cross-check: **1,859 villages**, **93 projects**, **408 complaints**, **4 users**, and **245 generated reports**.

Four related UI defects were confirmed and fixed:

1. An unauthenticated or logged-out browser was initialized with a hardcoded Administrator identity.
2. The complete navigation sidebar and administrator presentation remained visible without a valid session.
3. Invalid/expired token cleanup did not return the interface to the login page.
4. The dashboard produced page-level horizontal overflow at 390 × 844 because a wide table influenced the flex/grid minimum width.

## Test environment and startup

| Item | Result | Evidence |
|---|---|---|
| Python | PASS | Python 3.13.2 |
| Node.js | PASS | Node 22.14.0 / npm 10.9.2 |
| Backend | PASS | `http://127.0.0.1:8000` |
| Frontend | PASS | `http://localhost:5173` |
| API documentation | PASS | `http://127.0.0.1:8000/docs`, HTTP 200 |
| Health endpoint | PASS | `/api/health`, `HEALTHY`, database `Connected` |
| API proxy | PASS | Axios uses `/api`; Vite live calls completed without failed responses |
| SQLite fallback | PASS | Existing `nagpur_villages.db` used without destructive reset |
| PostgreSQL | PARTIALLY WORKING | Driver loads, but configured local PostgreSQL credentials are rejected; SQLite fallback remains operational |
| DistilBERT assets | PASS | Local tokenizer and 541 MB `model.safetensors` loaded |
| Copied `backend/venv` | BLOCKED | It references missing `C:\Program Files\Python313\python.exe`; active Python user environment was used |

The actual FastAPI OpenAPI URL is `/api/openapi.json`; the interactive documentation remains `/docs`.

## Application feature inventory

### Frontend pages

The application contains 15 primary page components: Login, Dashboard, Village Directory, Village Detail, Population Analytics, Amenities, Citizen Complaints, Priority Analysis, SHAP Explainability, GIS Hotspots, Projects, Budget Optimizer, Scenario Simulator, Reports, and Settings.

Navigation is application-state based rather than URL-router based. Refresh preserves authentication but returns to the default dashboard rather than a page-specific URL.

### Backend and data inventory

- 76 documented API operations across authentication, administrator, officer, villages, projects, complaints, optimization, scenarios, simulation, prediction, explainability, GIS, hotspots, reports, health, and root endpoints.
- Roles: Administrator and Officer.
- Database models: Village, VillageDemographics, VillageAmenities, VillageSector, Project, CitizenComplaint, User, DistrictBudget, PriorityPrediction, Explanation, HotspotCluster, OptimizationRun, OptimizationResult, OptimizationSelectedProject, ScenarioResult, ScenarioSelectedProject, and GeneratedReport.
- ML/analytics: XGBoost priority prediction, SHAP local/global explanations, multilingual DistilBERT complaint classification, DBSCAN hotspot analysis, and OR-Tools project optimization.

## Feature-wise verification

| Module | Feature | Test Performed | Initial Status | Fix Applied | Final Status | Evidence |
|---|---|---|---|---|---|---|
| Authentication | Unauthenticated landing | Cleared browser storage and opened frontend | FAILED | Default identity removed; initial tab now depends on token | FIXED AND VERIFIED | Chrome opened login page with Guest identity |
| Authentication | Administrator login | Submitted displayed administrator credentials | PASS | None | PASS | Dashboard/sidebar appeared; login API HTTP 200 |
| Authentication | Officer login | Live API login | PASS | None | PASS | API audit HTTP 200 |
| Authentication | Invalid credentials/token | Backend tests and live invalid-token request | PASS | None | PASS | Invalid token HTTP 401 |
| Authentication | Logout and refresh | Browser logout followed by reload | FAILED | Session-null initialization and login redirect | FIXED AND VERIFIED | Login persisted after refresh |
| Authentication | Expired token handling | Code path review plus invalid-token API check | PARTIALLY WORKING | Invalid token now clears all session keys and redirects | FIXED AND VERIFIED | UI cleanup logic and API 401 |
| Authentication | Password change | Endpoint and permission inspection only | NOT TESTED | None | NOT TESTED | Avoided changing existing account credentials |
| RBAC | Officer administrator restriction | Direct `/api/admin/users` request with officer JWT | PASS | None | PASS | HTTP 403 |
| RBAC | Administrator access | Direct administrator JWT request | PASS | None | PASS | HTTP 200 |
| Navigation | All accessible pages | Clicked 12 sidebar destinations in Chrome | PASS | None | PASS | All pages rendered; no failed network responses |
| Dashboard | Statistics and charts | Browser render plus village-count DB cross-check | PASS | None | PASS | UI/API/SQLite all report 1,859 villages |
| Dashboard | Responsive layout | Four viewport sizes | FAILED | Added flex/grid minimum-width containment and page overflow boundary | FIXED AND VERIFIED | 1920, 1366, 768, and 390 widths have no page-level overflow |
| Villages | Directory/search/filter/pagination/details | Browser page load and backend regression tests | PASS | None | PASS | Existing village API and filtering tests pass |
| Villages | CRUD and RBAC | Automated admin/RBAC tests | PASS | None | PASS | 109-test suite includes create/update/delete authorization |
| Population | Analytics page | Browser navigation and API load | PASS | None | PASS | Page rendered without console/network errors |
| Amenities | Deficit and amenity data | Browser navigation and village amenity tests | PASS | None | PASS | Page/API tests pass |
| Projects | Lifecycle, status, filters, persistence | Backend CRUD/integration tests; browser page render | PASS | None | PASS | Full project test module passes |
| Projects | Invalid inputs and constraints | Backend validation tests | PASS | None | PASS | Missing/invalid budget and eligibility tests pass |
| Optimization | ₹0/30/50/75/100/200 lakh | Live authenticated matrix | PASS | None | PASS | Every allocation stayed within budget and balanced to ±₹0.01 lakh |
| Optimization | Filters and maximum count | Bhiwapur + Water + max 1 live request | PASS | None | PASS | All selected records matched scope; count ≤1 |
| Optimization | Eligibility/dependencies/mutual exclusion | Regression and integration tests | PASS | None | PASS | Optimizer test modules pass |
| Optimization | INR/lakh conversion | Live mathematical assertions | PASS | None | PASS | Allocated + remaining = envelope |
| Optimization | Browser execution/charts | Clicked optimizer action in Chrome | PASS | None | PASS | OPTIMAL result and selected-project UI rendered |
| Optimization | Catalogue | Catalogue endpoint and unit tests | PASS | None | PASS | Restored canonical 24-project catalogue retained |
| Scenarios | Single/presets/history/retrieval | Live APIs and scenario regression tests | PASS | None | PASS | Scenario tests pass |
| Scenarios | Budget invariants | ₹30/50/100 lakh live runs | PASS | None | PASS | Each cost stayed within budget and balanced with remaining budget |
| Scenarios | Standalone comparison | Compared live database optimizer with scenario service | PARTIALLY WORKING | No change: sources intentionally differ | PARTIALLY WORKING | API optimizer uses 93 database projects; scenario simulator uses canonical 24-project catalogue, so portfolios differ |
| Complaints | Page/queue/filters/modal | Browser page and backend tests | PASS | None in this audit | PASS | Page rendered with no runtime/network errors |
| Complaints | Rapid typing/debounce | Filled two classifier texts 300 ms apart | PASS | None in this audit | PASS | Final Water prediction rendered; no stale response |
| Complaints | Six sectors | Eight live classifications | PASS | None | PASS | Water, Roads, Electricity, Healthcare, Education, Sanitation matched expected categories |
| Complaints | English/Marathi/Hindi | Live multilingual calls | PASS | None | PASS | Marathi Roads 0.7319; Hindi Electricity 0.8904 |
| Complaints | Submission/manual correction/persistence | Backend workflow tests | PASS | None | PASS | Classification, storage, override tests pass |
| XGBoost | Load/inference/metrics/bounds | Backend ML and QA tests | PASS | None | PASS | Prediction and metrics tests pass |
| XGBoost | Serialization compatibility | Loaded existing artifacts under scikit-learn 1.8.0 | PARTIALLY WORKING | No dependency change | PARTIALLY WORKING | Inference passes; artifact reports it was serialized with 1.9.1 |
| SHAP | Local/global/additivity/charts | Browser page plus six explanation tests | PASS | None | PASS | Additivity and positive/negative contribution tests pass |
| GIS | Map/GeoJSON/hotspots/clusters | Browser map page plus GIS regression tests | PASS | None | PASS | GeoJSON and hotspot APIs HTTP 200 |
| Reports | Generate/list/details/PDF/Excel | Backend report tests and browser page | PASS | None | PASS | JSON/PDF/Excel tests pass; 245 report records present |
| Settings | System/models/database/users | Administrator browser navigation and APIs | PASS | None | PASS | Settings rendered; admin users API HTTP 200 |
| Database | Counts and persistence | Direct read-only SQLite queries and integration tests | PASS | None | PASS | 1,859 villages; 93 projects; 408 complaints; 4 users |
| Database | Rollback/invalid IDs | Regression tests | PASS | None | PASS | 404, validation, and rollback paths pass |
| Database | Simultaneous write contention | Not stress-tested | NOT TESTED | None | NOT TESTED | Requires a dedicated disposable database/load test |
| Frontend | Production compilation | `npm --prefix frontend run build` | PASS | None | PASS | 2,294 modules transformed |
| Startup | Validation and launch | Startup script and live URL probes | PASS | None | PASS | Automated validation passes and both URLs respond |

## Bugs discovered and fixed

### QA-01 — Unauthenticated administrator identity (High)

**Root cause:** `App.jsx` returned a hardcoded Collector/Administrator object whenever local storage had no user. A logged-out refresh therefore recreated an apparent administrator session.

**Fix:** Defaulted the user to `null`, selected Login when no token exists, cleared all session keys on invalid tokens, and redirected invalid sessions to Login.

### QA-02 — Restricted navigation visible before login (High)

**Root cause:** The sidebar and administrator-style navbar badge were rendered regardless of authentication state.

**Fix:** The sidebar is now rendered only for an authenticated user. The navbar shows Guest/Unauthenticated without a logout control before login.

### QA-03 — Mobile horizontal overflow (Medium)

**Root cause:** A wide critical-villages table contributed its minimum content width through nested grid/flex containers at 390 px.

**Fix:** Added `min-w-0` and `max-w-full` containment and prevented page-level horizontal escape while retaining the table’s local horizontal scrolling.

## Browser automation evidence

Playwright drove installed Google Chrome in headless mode. It did not use mocked responses.

- [Login](screenshots/01-login.png)
- [Dashboard](screenshots/02-dashboard.png)
- [Budget optimization](screenshots/03-budget-optimization.png)
- [Complaint classification](screenshots/04-complaints.png)
- [Desktop 1920×1080](screenshots/responsive-desktop.png)
- [Laptop 1366×768](screenshots/responsive-laptop.png)
- [Tablet 768×1024](screenshots/responsive-tablet.png)
- [Mobile 390×844](screenshots/responsive-mobile.png)
- Machine-readable results: [browser_results.json](browser_results.json)

## API, mathematical, ML, and database evidence

- Machine-readable live API results: [api_results.json](api_results.json)
- Audit runner: [api_audit.py](api_audit.py)
- Browser runner: [browser_audit.mjs](browser_audit.mjs)
- OpenAPI: 67 paths / 76 operations.
- Optimization budget ceiling and balance checks passed at six budgets.
- No duplicate selection was observed; maximum count and combined taluka/sector scope passed.
- DistilBERT loaded the existing local model; no fallback prediction was used in tested calls.
- SHAP additivity and XGBoost inference passed the regression suite.

## Modified and created files

### Application fixes in this audit

- `frontend/src/App.jsx`
- `frontend/src/components/Navbar.jsx`
- `frontend/src/pages/DashboardPage.jsx`

### QA artifacts created

- `qa_reports/FULL_FUNCTIONAL_AUDIT.md`
- `qa_reports/browser_audit.mjs`
- `qa_reports/mobile_overflow.mjs`
- `qa_reports/api_audit.py`
- `qa_reports/browser_results.json`
- `qa_reports/api_results.json`
- `qa_reports/screenshots/*.png`

The optimizer and complaint files already modified in the immediately preceding repair task were preserved and regression-tested.

## Remaining limitations and blockers

1. **PostgreSQL authentication:** configured localhost credentials fail. Credentials and data were not changed; SQLite fallback is healthy.
2. **Broken copied virtual environment:** `backend/venv` points to a Python path absent on this machine.
3. **scikit-learn warning:** the scaler artifact records 1.9.1 while runtime is 1.8.0. Predictions pass, but exact cross-version reproducibility is not guaranteed.
4. **Scenario candidate source:** scenario simulations intentionally use the canonical 24-project catalogue, whereas the main API optimizer uses 93 persisted projects. Equal budgets can therefore produce different valid portfolios.
5. **Frontend deep links:** navigation is state-based; there are no page-specific URLs to restore after refresh.
6. **Concurrency:** simultaneous destructive writes were not load-tested against a disposable database.
7. **Bundle size:** Vite reports a non-fatal JavaScript chunk-size warning (approximately 1.13 MB before gzip).
8. **Destructive browser CRUD:** create/delete user, village, and project flows were covered by automated backend tests but were not repeated through Chrome against preserved user data.

## Commands

From the project root:

```powershell
python -m pytest backend/tests -v --tb=short
npm --prefix frontend run build
powershell -NoProfile -ExecutionPolicy Bypass -File .\run_dev.ps1
```

Optional repeatable audit commands (requires local Playwright under `frontend/node_modules`):

```powershell
python qa_reports/api_audit.py
node qa_reports/browser_audit.mjs
```

## Final academic-demonstration assessment

The application is suitable for an academic demonstration: startup, authentication, all primary pages, live AI/optimization workflows, API contracts, database reads/persistence tests, responsive layouts, and exports have verified evidence. It should not be represented as production-ready until PostgreSQL configuration, environment reproducibility, concurrency testing, deep-link routing, and the scikit-learn artifact/runtime mismatch are resolved.
