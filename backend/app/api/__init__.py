from backend.app.api.villages import router as villages_router
from backend.app.api.projects import router as projects_router
from backend.app.api.prediction import router as prediction_router, ml_router
from backend.app.api.explainability import router as explainability_router, explanations_router
from backend.app.api.optimization import router as optimization_router
from backend.app.api.complaints import router as complaints_router
from backend.app.api.gis import router as gis_router
from backend.app.api.hotspots import router as hotspots_router
from backend.app.api.scenarios import router as scenarios_router
from backend.app.api.simulation import router as simulation_router
from backend.app.api.reports import router as reports_router
from backend.app.api.auth import router as auth_router
from backend.app.api.admin import router as admin_router
from backend.app.api.officer import router as officer_router

__all__ = [
    "villages_router",
    "projects_router",
    "prediction_router",
    "ml_router",
    "explainability_router",
    "explanations_router",
    "optimization_router",
    "complaints_router",
    "gis_router",
    "hotspots_router",
    "scenarios_router",
    "simulation_router",
    "reports_router",
    "auth_router",
    "admin_router",
    "officer_router",
]
