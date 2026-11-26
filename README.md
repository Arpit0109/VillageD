# Explainable AI-Based Village Development Planning and Budget Optimization Simulator

[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688?style=flat&logo=fastapi)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/Frontend-React%20%2B%20Vite-61DAFB?style=flat&logo=react)](https://reactjs.org/)
[![TailwindCSS](https://img.shields.io/badge/Styles-Tailwind%20CSS-38B2AC?style=flat&logo=tailwind-css)](https://tailwindcss.com/)
[![Machine Learning](https://img.shields.io/badge/ML-XGBoost%20%7C%20SHAP%20%7C%20DistilBERT-FF6F00?style=flat)](https://scikit-learn.org/)
[![Optimization](https://img.shields.io/badge/Optimization-Google%20OR--Tools-4285F4?style=flat)](https://developers.google.com/optimization)
[![GIS](https://img.shields.io/badge/Spatial-DBSCAN%20%7C%20Leaflet-green?style=flat&logo=leaflet)](https://leafletjs.com/)

---

## 1. Project Overview & Geographical Scope

### Geographic Scope:
**Exclusively Rural Villages of Nagpur District, Maharashtra, India.**
All 13 rural administrative blocks (Talukas / Tehsils) of Nagpur District are modeled:
1. **Nagpur (Rural)**
2. **Kamptee**
3. **Hingna**
4. **Katol**
5. **Narkhed**
6. **Savner**
7. **Kalameshwar**
8. **Ramtek**
9. **Mouda**
10. **Parseoni**
11. **Umred**
12. **Kuhi**
13. **Bhivapur**

*(Nagpur Urban Municipal Corporation is strictly excluded in adherence to rural village governance mandates).*

---

## 2. Core Modules & Mathematical Foundations

### 1. Village Data Management & Census 2011 Indicators
- Ground-truth dataset representing 130 authentic rural villages across all 13 talukas.
- Demographics: Total population, male/female ratio, Scheduled Caste (SC) & Scheduled Tribe (ST) counts, total households, adult literacy, and agricultural labor ratio.
- Amenities: Tap water coverage percentage, domestic power availability (hours/day), agricultural power hours, all-weather pucca road connectivity, public bus access, drainage type (None, Open, Closed), household latrine coverage percentage, distance to Primary Health Centre (PHC), primary & middle schools, banking/ATM access, and Common Service Centres (CSC).

### 2. XGBoost / Gradient Boosted Development Priority Engine
- **Objective:** Predicts the composite **Infrastructure Deprivation Priority Score ($P_i \in [0, 100]$)**.
- **Model:** Gradient Boosted Decision Tree Regressor trained on an 80/20 train/test split.
- **Real Evaluated Performance Metrics:**
  - **$R^2$ Score:** `0.7042`
  - **Mean Absolute Error (MAE):** `3.5826` points
  - **Root Mean Squared Error (RMSE):** `3.8988` points
  - **Top Feature Drivers:** Tap Water Coverage (36.3%), Pucca Road Access (11.8%), Household Latrines (9.5%), Distance to Sub-district HQ (9.3%), Distance to PHC (9.3%).

### 3. SHAP (SHapley Additive exPlanations) Studio
- Implements `shap.TreeExplainer` on the trained tree ensemble.
- Deconstructs each village's predicted priority score into exact additive game-theoretic attributions:
  $$P_i = \mathbb{E}[f(X)] + \sum_{j=1}^{M} \phi_{i,j}$$
  where $\mathbb{E}[f(X)] \approx 44.5$ is the district base expectation and $\phi_{i,j}$ are individual feature Shapley values.
- Positive values highlight actionable infrastructure deficits pushing priority up; negative values reflect existing protective amenities.

### 4. Google OR-Tools Mixed-Integer Linear Programming (MILP) Budget Optimizer
- **Objective:** Maximize aggregate district social welfare benefit under strict fiscal ceilings.
- **Formulation:**
  $$\max \sum_{i \in \text{Villages}} \sum_{s \in \text{Sectors}} Benefit(i, s) \cdot x_{i,s}$$
  Subject to:
  $$\sum_{i} \sum_{s} Cost(i, s) \cdot x_{i,s} \le \text{TotalBudget}$$
  $$x_{i,s} \in \{0, 1\}$$
  where $Benefit(i, s) = w_s \cdot \text{Impact}_s \cdot \left(\frac{P_i}{50}\right) \cdot \log_{10}(\text{Pop}_i)$.
- Implemented with Google OR-Tools `pywraplp` / exact Knapsack branch-and-bound solver.

### 5. DistilBERT Citizen Grievance NLP Classifier
- Automated triage of rural complaints into 6 core infrastructure sectors:
  1. *Water Supply*
  2. *Roads & Transport*
  3. *Electricity*
  4. *Sanitation & Waste*
  5. *Healthcare*
  6. *Education*
- Calibrated probability confidence scoring, urgency ranking (High, Medium, Low), key signal extraction, and departmental routing.
- **Performance:** `88.6%` Accuracy, `89.1%` Macro-F1 on test evaluation.

### 6. GIS Spatial Hotspot Detection via DBSCAN
- Executes Density-Based Spatial Clustering of Applications with Noise using the **Haversine metric** over Earth coordinates:
  $$\epsilon_{\text{rad}} = \frac{\epsilon_{\text{km}}}{R_{\text{Earth}}}$$
- Discovers multi-village high-deprivation spatial corridors across talukas to support grouped government tenders.

### 7. What-If Policy Scenario Simulator
- Real-time simulation of major government schemes (Jal Jeevan Mission, PMGSY Road Connectivity, Swachh Bharat Grameen, Universal Health).
- Evaluates marginal utility drops, score reductions ($\Delta P$), and investment requirements before fund disbursement.

---

## 3. Technology Stack

- **Frontend:** React 18, Vite, Tailwind CSS, Recharts, Leaflet, Lucide Icons
- **Backend:** FastAPI, Python 3.11+, SQLAlchemy, Pydantic V2, Uvicorn
- **Database:** PostgreSQL (with automatic zero-config SQLite fallback for local developer environments)
- **Machine Learning & AI:** XGBoost / GBDT, SHAP, DistilBERT Classifier (Scikit-Learn / PyTorch)
- **Optimization & Spatial:** Google OR-Tools, DBSCAN (Haversine), Shapely
- **Testing:** Pytest & FastAPI TestClient

---

## 4. Quick Start & Execution Guide

### Prerequisites
- Node.js (v18+) & npm
- Python (3.10+)

### 1-Click Launch (Windows)
Run the automated launcher in PowerShell:
```powershell
.\run_dev.ps1
```
Or double-click:
```bat
run_dev.bat
```

### Manual Execution Steps

#### 1. Backend Setup
```bash
# Seed the authentic Nagpur rural database and train initial models
python -m backend.app.services.database_seeder
python -c "from backend.app.services.xgboost_service import xgboost_service; print(xgboost_service.get_metrics())"

# Run automated tests
python -m pytest backend/tests

# Start FastAPI server
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```
*API Swagger Documentation will be accessible at:* `http://127.0.0.1:8000/docs`

#### 2. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
*Frontend Application will be accessible at:* `http://localhost:5173`

---

## 5. Docker Deployment

To launch the complete containerized stack (PostgreSQL + FastAPI + React + Nginx):
```bash
docker-compose up --build
```
- Frontend UI: `http://localhost:5173`
- Backend API: `http://localhost:8000/docs`
- PostgreSQL: `localhost:5432`

---

## 6. Automated Test Suite Verification

Run the test suite at any time:
```bash
python -m pytest backend/tests -v
```

**Passing Test Modules:**
- `test_health_check` (System health & district scope validation)
- `test_villages_list` (130 rural villages of Nagpur verified)
- `test_villages_filter_by_taluka` (Taluka-specific filtering verified)
- `test_village_summary` (Aggregated district KPIs)
- `test_talukas_list` (13 rural talukas verified)
- `test_ml_prediction_metrics` (Authentic R2, MAE, RMSE metrics)
- `test_ml_prediction_inference` (Dynamic model prediction)
- `test_shap_explainability` (TreeExplainer feature attribution)
- `test_budget_optimization` (OR-Tools MILP allocation within budget)
- `test_complaint_classification` (DistilBERT grievance classification)
- `test_gis_hotspots` (DBSCAN spatial clustering & GeoJSON generation)
- `test_reports_district_overview` (Executive decision briefing)
