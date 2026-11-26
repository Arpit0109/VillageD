# System Architecture Document
## Explainable AI-Based Village Development Planning and Budget Optimization Simulator

**Geographical Scope:** Exclusively Rural Villages of Nagpur District, Maharashtra, India (13 Rural Talukas)  
**System Classification:** Decision-Support System (DSS) & Policy Simulator for District Administration

---

### 1. Executive Summary & Vision

The **Explainable AI-Based Village Development Planning and Budget Optimization Simulator** is an evidence-based computational decision-support system designed for the District Collectorate of Nagpur, Zilla Parishad Nagpur, and District Planning Committees (DPC).

Its mission is to transform rural development planning from heuristic or discretionary fund allocation into an equitable, mathematically rigorous, and fully transparent algorithmic governance framework.

---

### 2. Architectural Principles & System Design

```
+---------------------------------------------------------------------------------------+
|                                    PRESENTATION LAYER                                 |
|   React 18 + Vite + Tailwind CSS + Lucide Icons + Recharts (KPIs & Attributions)      |
|                       Leaflet GIS Map (DBSCAN Spatial Layer)                          |
+-------------------------------------------+-------------------------------------------+
                                            | (REST JSON over HTTP / Axios)
+-------------------------------------------v-------------------------------------------+
|                                    APPLICATION API LAYER                              |
|   FastAPI Application Framework (Uvicorn ASGI, Pydantic V2 Schemas, CORS Middleware)  |
|   Routers: /api/villages, /api/prediction, /api/explainability, /api/optimization,    |
|            /api/complaints, /api/gis, /api/simulation, /api/reports, /api/health      |
+-------------------------------------------+-------------------------------------------+
                                            |
         +----------------------------------+----------------------------------+
         |                                                                     |
+--------v-----------------------------------+       +-------------------------v--------+
|           INTELLIGENCE & AI LAYER          |       |         PERSISTENCE LAYER        |
| - XGBoost: Priority Score Inference        |       | - PostgreSQL (Primary Production)|
| - SHAP: TreeExplainer Additive Attributions|       | - SQLite (Zero-Config Fallback)  |
| - Google OR-Tools: MILP Knapsack Optimizer |       | - SQLAlchemy 2.0 ORM Models      |
| - DistilBERT: Grievance NLP Classifier     |       | - Census 2011 Verified Schema    |
| - DBSCAN: Haversine Spatial GIS Clustering |       | - Seed Datasets & GeoJSON        |
+--------------------------------------------+       +----------------------------------+
```

---

### 3. Modular Folder Structure & Responsibilities

| Directory | Responsibility & Modular Scope |
| :--- | :--- |
| `frontend/` | React.js + Vite client application, Tailwind design system, Recharts data visualizations, Leaflet interactive spatial layers, API clients. |
| `backend/` | FastAPI REST service, SQLAlchemy models, Pydantic DTOs, endpoint controllers, dependency injection, and health checks. |
| `ml_models/` | Serialized model artifacts (`.joblib`, `.json` metrics) for XGBoost, SHAP Explainer, and DistilBERT Classifier. |
| `datasets/` | Raw and curated Census 2011 Village Directory data, authentic coordinates, and citizen grievance corpuses for Nagpur. |
| `data_preprocessing/` | Data sanitation scripts, demographic feature engineering, missing value imputation, and Census format parsers. |
| `optimization/` | Google OR-Tools Mixed-Integer Linear Programming (MILP) model definitions, knapsack constraints, and objective functions. |
| `gis/` | DBSCAN spatial clustering algorithms (Haversine metric), GeoJSON builders, bounding polygons, and spatial corridor analysis. |
| `database/` | Database migrations, table definitions, connection pooling, and resilient dual-engine (PostgreSQL/SQLite) handlers. |
| `tests/` | Automated unit, integration, and load test suites across backend endpoints and machine learning pipelines. |
| `documentation/` | Architecture blueprints, mathematical formulations, user manuals, and API swagger contracts. |
| `deployment/` | Multi-stage Dockerfiles, Docker Compose configurations, and production reverse-proxy (Nginx) profiles. |

---

### 4. Mathematical Formulations

#### 4.1. Infrastructure Deprivation Priority Index ($P_i$)
Each rural village $i$ in Nagpur is evaluated on a composite deficit scale:
$$P_i = \sum_{k=1}^{6} w_k \cdot D_{i,k}$$
Where $D_{i,k} \in [0, 100]$ represents sector deprivation:
1. **Drinking Water Deprivation ($w_1 = 0.25$):** Uncovered tap water population + quality risk.
2. **Road Connectivity Deprivation ($w_2 = 0.20$):** Kutcha road penalty + bus absence + distance to taluka headquarters.
3. **Sanitation Deprivation ($w_3 = 0.20$):** Latrine deficit + open drainage penalty.
4. **Healthcare Deprivation ($w_4 = 0.15$):** Distance to Primary Health Centre (PHC) and sub-centres.
5. **Education Deprivation ($w_5 = 0.10$):** Middle school deficit + adult illiteracy.
6. **Power Deprivation ($w_6 = 0.10$):** Domestic and agricultural load-shedding hours.

#### 4.2. Explainable AI via SHAP
For any village prediction, the priority score decomposes into exact game-theoretic Shapley values:
$$P_i = \mathbb{E}[f(X)] + \sum_{j=1}^{M} \phi_{i,j}$$
Where $\mathbb{E}[f(X)] \approx 44.5$ is the district base expectation and $\phi_{i,j}$ quantifies how feature $j$ shifts urgency up (deficit) or down (protective amenity).

#### 4.3. Constrained Budget Optimization (Google OR-Tools)
Maximize total district social benefit under a fiscal ceiling $B$:
$$\max \sum_{i \in \text{Villages}} \sum_{s \in \text{Sectors}} Benefit(i, s) \cdot x_{i,s}$$
Subject to:
$$\sum_{i} \sum_{s} Cost(i, s) \cdot x_{i,s} \le B$$
$$x_{i,s} \in \{0, 1\}$$
Where:
$$Benefit(i, s) = w_s \cdot \text{Impact}_s \cdot \left(\frac{P_i}{50}\right) \cdot \log_{10}(\text{Pop}_i)$$

#### 4.4. DBSCAN Spatial Clustering (GIS)
Clustering over coordinates $(lat_i, lon_i)$ using Haversine distance:
$$d(i, j) = 2 R_{\text{Earth}} \arcsin\left(\sqrt{\sin^2\left(\frac{\Delta \phi}{2}\right) + \cos(\phi_i)\cos(\phi_j)\sin^2\left(\frac{\Delta \lambda}{2}\right)}\right)$$
Identifies co-located severely deprived villages to enable unified administrative tenders.

---

### 5. Verification & Health Monitoring

The service exposes a dedicated `/api/health` endpoint returning system operational status, district boundary conformance, and available computational modules.
