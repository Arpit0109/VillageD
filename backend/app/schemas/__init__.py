"""
Pydantic schemas for request validation and response serialization.
"""

from backend.app.schemas.common import HealthResponse, ErrorResponse, PaginationMeta
from backend.app.schemas.village import (
    VillageResponse,
    VillageListResponse,
    VillageSummary,
    VillageDemographicsResponse,
    VillageAmenitiesResponse,
    VillageSectorResponse,
)
from backend.app.schemas.project import (
    ProjectBase,
    ProjectCreate,
    ProjectResponse,
    ProjectListResponse,
)
from backend.app.schemas.complaint import (
    ComplaintBase,
    ComplaintCreate,
    ComplaintResponse,
    ComplaintListResponse,
    ComplaintClassificationRequest,
    ComplaintClassificationResponse,
)
from backend.app.schemas.budget import (
    DistrictBudgetCreate,
    DistrictBudgetResponse,
)
from backend.app.schemas.ml import (
    PredictionRequest,
    PredictionResponse,
    ModelMetricsResponse,
    ShapExplanationResponse,
)
from backend.app.schemas.optimization import (
    BudgetOptimizationRequest,
    BudgetOptimizationResponse,
    ProjectAllocation,
)

__all__ = [
    "HealthResponse",
    "ErrorResponse",
    "PaginationMeta",
    "VillageResponse",
    "VillageListResponse",
    "VillageSummary",
    "VillageDemographicsResponse",
    "VillageAmenitiesResponse",
    "VillageSectorResponse",
    "ProjectBase",
    "ProjectCreate",
    "ProjectResponse",
    "ProjectListResponse",
    "ComplaintBase",
    "ComplaintCreate",
    "ComplaintResponse",
    "ComplaintListResponse",
    "ComplaintClassificationRequest",
    "ComplaintClassificationResponse",
    "DistrictBudgetCreate",
    "DistrictBudgetResponse",
    "PredictionRequest",
    "PredictionResponse",
    "ModelMetricsResponse",
    "ShapExplanationResponse",
    "BudgetOptimizationRequest",
    "BudgetOptimizationResponse",
    "ProjectAllocation",
]
