from pydantic import BaseModel, ConfigDict
from typing import Optional, Any, List


class HealthResponse(BaseModel):
    status: str
    app_name: str
    scope: str
    database: str
    census_records: int
    models_ready: bool
    version: str = "2.0.0"

    model_config = ConfigDict(from_attributes=True)


class ErrorResponse(BaseModel):
    success: bool = False
    error: str
    detail: Optional[Any] = None
    status_code: int


class PaginationMeta(BaseModel):
    total: int
    page: int
    limit: int
    total_pages: int
