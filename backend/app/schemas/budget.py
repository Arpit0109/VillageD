from pydantic import BaseModel, ConfigDict, Field
from typing import Optional, List
from datetime import datetime


class DistrictBudgetBase(BaseModel):
    fiscal_year: str = Field(..., description="Fiscal year string e.g. 2026-2027")
    total_budget: float = Field(..., gt=0, description="Total budget in INR")
    allocated_water: float = Field(default=0.0, ge=0)
    allocated_education: float = Field(default=0.0, ge=0)
    allocated_healthcare: float = Field(default=0.0, ge=0)
    allocated_roads: float = Field(default=0.0, ge=0)
    allocated_electricity: float = Field(default=0.0, ge=0)
    allocated_sanitation: float = Field(default=0.0, ge=0)
    unallocated_funds: float = Field(default=0.0, ge=0)
    status: str = Field(default="Draft")


class DistrictBudgetCreate(DistrictBudgetBase):
    pass


class DistrictBudgetResponse(DistrictBudgetBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
