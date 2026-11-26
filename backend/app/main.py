import logging
from fastapi import FastAPI, Request, status, HTTPException
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException as StarletteHTTPException
from contextlib import asynccontextmanager

from backend.app.config import settings
from backend.app.database import engine, Base
from backend.app.services.database_seeder import seed_database
from backend.app.api import (
    villages_router,
    projects_router,
    prediction_router,
    ml_router,
    explainability_router,
    explanations_router,
    optimization_router,
    complaints_router,
    gis_router,
    hotspots_router,
    scenarios_router,
    simulation_router,
    reports_router,
    auth_router,
    admin_router,
    officer_router
)
from backend.app.database import SessionLocal
from backend.app.services.auth_service import auth_service

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("village_ai_backend")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Ensure tables exist and seed data if needed
    logger.info("Initializing normalized database schema...")
    Base.metadata.create_all(bind=engine)
    logger.info("Verifying initial Nagpur District rural dataset...")
    try:
        seed_database(force_reseed=False)
        db_init = SessionLocal()
        auth_service.seed_initial_users_if_needed(db_init)
        db_init.close()
    except Exception as e:
        logger.error(f"Error during startup data seeding: {e}")
    yield
    # Shutdown
    logger.info("Shutting down Nagpur Village AI Backend.")


app = FastAPI(
    title=settings.PROJECT_NAME,
    description="""
# Explainable AI-Based Village Development Planning and Budget Optimization Simulator

### Geographical Scope:
Strictly rural villages of **Nagpur District, Maharashtra, India** (13 rural talukas: Nagpur Rural, Hingna, Kamptee, Katol, Narkhed, Savner, Kalameshwar, Ramtek, Mauda, Parseoni, Umred, Kuhi, Bhiwapur).

### Core Capabilities:
- **Village Registry & Amenities**: Normalized database containing all 1,859 authentic Census 2011 rural villages.
- **Projects & Budget Tracking**: Capital expenditure, village development project proposals, and sector allocations.
- **Machine Learning Priority Prediction**: XGBoost regression estimating infrastructure deficit priorities (0–100).
- **Explainable AI**: SHAP values uncovering demographic and amenity drivers behind priority decisions.
- **Grievance NLP Classification**: DistilBERT classifying citizen complaints into municipal sectors with priority urgency.
- **GIS Hotspot Clustering**: Spatial DBSCAN grouping under-served contiguous rural villages.
- **OR-Tools Mathematical Optimization**: Constrained Knapsack budget optimization for maximum welfare impact.
    """,
    version="2.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/api/openapi.json"
)

# CORS Middleware for React Vite frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In development allow all origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Centralized Exception Handlers ---

@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error": "HTTP Error",
            "detail": exc.detail,
            "status_code": exc.status_code,
        }
    )


HTTP_422_STATUS = getattr(status, "HTTP_422_UNPROCESSABLE_CONTENT", 422)

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=HTTP_422_STATUS,
        content={
            "success": False,
            "error": "Input Validation Error",
            "detail": exc.errors(),
            "status_code": HTTP_422_STATUS,
        }
    )


@app.exception_handler(SQLAlchemyError)
async def sqlalchemy_exception_handler(request: Request, exc: SQLAlchemyError):
    logger.error(f"Database Error: {str(exc)}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "success": False,
            "error": "Database Transaction Error",
            "detail": "An internal database error occurred while processing the request.",
            "status_code": status.HTTP_500_INTERNAL_SERVER_ERROR,
        }
    )


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled Exception: {str(exc)}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "success": False,
            "error": "Internal Server Error",
            "detail": str(exc),
            "status_code": status.HTTP_500_INTERNAL_SERVER_ERROR,
        }
    )


# Include all API routers
app.include_router(villages_router, prefix=settings.API_V1_PREFIX)
app.include_router(projects_router, prefix=settings.API_V1_PREFIX)
app.include_router(prediction_router, prefix=settings.API_V1_PREFIX)
app.include_router(ml_router, prefix=settings.API_V1_PREFIX)
app.include_router(explainability_router, prefix=settings.API_V1_PREFIX)
app.include_router(explanations_router, prefix=settings.API_V1_PREFIX)
app.include_router(optimization_router, prefix=settings.API_V1_PREFIX)
app.include_router(complaints_router, prefix=settings.API_V1_PREFIX)
app.include_router(gis_router, prefix=settings.API_V1_PREFIX)
app.include_router(hotspots_router, prefix=settings.API_V1_PREFIX)
app.include_router(scenarios_router, prefix=settings.API_V1_PREFIX)
app.include_router(simulation_router, prefix=settings.API_V1_PREFIX)
app.include_router(reports_router, prefix=settings.API_V1_PREFIX)
app.include_router(auth_router, prefix=settings.API_V1_PREFIX)
app.include_router(admin_router, prefix=settings.API_V1_PREFIX)
app.include_router(officer_router, prefix=settings.API_V1_PREFIX)


@app.get("/api/health", tags=["Health"])
def health_check():
    from backend.app.database import SessionLocal
    from backend.app.models.village import Village

    db = SessionLocal()
    try:
        count = db.query(Village).count()
        db_status = "Connected"
    except Exception as e:
        count = 0
        db_status = f"Error: {e}"
    finally:
        db.close()

    return {
        "status": "HEALTHY",
        "project": settings.PROJECT_NAME,
        "geographical_scope": settings.PROJECT_SCOPE,
        "district": settings.TARGET_DISTRICT,
        "state": settings.TARGET_STATE,
        "talukas_covered": 13,
        "database_status": db_status,
        "census_villages_count": count,
        "modules": [
            "Village Data Management",
            "Population & Amenities Analysis",
            "XGBoost Priority Prediction",
            "DistilBERT Complaint Classification",
            "SHAP Explainable AI",
            "DBSCAN GIS Hotspots",
            "OR-Tools Budget Optimization",
            "What-If Scenario Simulator",
            "Executive Reports & Analytics",
        ],
    }


@app.get("/", tags=["Root"])
def root_redirect():
    return {
        "message": "Nagpur Rural AI Village Simulator API",
        "docs_url": "/docs",
        "redoc_url": "/redoc",
        "health_check": "/api/health",
        "openapi_spec": "/api/openapi.json",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.app.main:app", host="127.0.0.1", port=8000, reload=True)
