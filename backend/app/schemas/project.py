from pydantic import BaseModel, ConfigDict, Field, model_validator
from typing import Optional, List, Union, Dict, Any
from datetime import datetime
import json


class ProjectBase(BaseModel):
    title: str = Field(..., min_length=3, max_length=200, description="Project title / name")
    description: Optional[str] = Field(default="", description="Project description")
    sector: str = Field(..., description="Development sector (Water, Roads, Education, Healthcare, Sanitation, Electricity)")
    estimated_cost: Optional[float] = Field(default=None, ge=0, description="Estimated project cost in INR (₹)")
    estimated_cost_lakhs: Optional[float] = Field(default=None, ge=0, description="Estimated cost in Lakhs")
    
    priority: Optional[int] = Field(default=3, ge=1, le=5, description="Project priority level (1=Low to 5=Critical)")
    priority_score: Optional[float] = Field(default=50.0, ge=0, le=100, description="Calculated priority score (0–100)")
    expected_impact: Optional[float] = Field(default=75.0, ge=0, le=100, description="Expected impact score (0–100)")
    duration_months: Optional[int] = Field(default=6, ge=1, le=120, description="Project duration in months")
    is_eligible: Optional[bool] = Field(default=True, description="Project eligibility flag")
    dependencies: Optional[Union[List[int], str]] = Field(default="[]", description="List of prerequisite project IDs")

    status: Optional[str] = Field(default="Proposed", description="Project status (Proposed, Approved, In Progress, Completed, Deferred)")
    allocated_budget: Optional[float] = Field(default=0.0, ge=0)
    beneficiaries_count: Optional[int] = Field(default=0, ge=0, description="Expected beneficiaries")
    target_completion_date: Optional[datetime] = None

    @model_validator(mode="after")
    def sync_cost_and_priority(self) -> "ProjectBase":
        # Synchronize INR and Lakhs
        if self.estimated_cost is None and self.estimated_cost_lakhs is not None:
            self.estimated_cost = round(self.estimated_cost_lakhs * 100000.0, 2)
        elif self.estimated_cost is not None and self.estimated_cost_lakhs is None:
            self.estimated_cost_lakhs = round(self.estimated_cost / 100000.0, 2)
        elif self.estimated_cost is None and self.estimated_cost_lakhs is None:
            self.estimated_cost = 1000000.0
            self.estimated_cost_lakhs = 10.0

        # Synchronize priority (1-5) and priority_score (0-100)
        if self.priority is not None and (self.priority_score is None or self.priority_score == 50.0):
            self.priority_score = float(self.priority * 20.0)
        elif self.priority_score is not None and self.priority is None:
            self.priority = max(1, min(5, round(self.priority_score / 20.0)))

        return self


class ProjectCreate(ProjectBase):
    village_id: int = Field(..., description="Target village database ID")
    project_code: Optional[str] = Field(default=None, description="Unique project code (auto-generated if omitted)")


class ProjectUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=3, max_length=200)
    description: Optional[str] = None
    village_id: Optional[int] = None
    sector: Optional[str] = None
    estimated_cost: Optional[float] = Field(default=None, ge=0)
    estimated_cost_lakhs: Optional[float] = Field(default=None, ge=0)
    priority: Optional[int] = Field(default=None, ge=1, le=5)
    priority_score: Optional[float] = Field(default=None, ge=0, le=100)
    expected_impact: Optional[float] = Field(default=None, ge=0, le=100)
    duration_months: Optional[int] = Field(default=None, ge=1, le=120)
    is_eligible: Optional[bool] = None
    dependencies: Optional[Union[List[int], str]] = None
    status: Optional[str] = None
    allocated_budget: Optional[float] = Field(default=None, ge=0)
    beneficiaries_count: Optional[int] = Field(default=None, ge=0)
    target_completion_date: Optional[datetime] = None


class ProjectStatusUpdate(BaseModel):
    status: str = Field(..., description="Updated project status (Proposed, Approved, In Progress, Completed, Deferred)")


class ProjectResponse(ProjectBase):
    id: int
    project_code: str
    village_id: int
    village_name: Optional[str] = None
    taluka_name: Optional[str] = None
    sub_district: Optional[str] = None
    dependencies_list: List[int] = Field(default_factory=list)
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class ProjectListResponse(BaseModel):
    items: List[ProjectResponse]
    total: int
    page: int
    limit: int
    total_pages: int

    model_config = ConfigDict(from_attributes=True)


class ProjectStatisticsResponse(BaseModel):
    total_projects: int
    proposed_projects: int
    approved_projects: int
    in_progress_projects: int
    completed_projects: int
    deferred_projects: int
    total_estimated_cost: float
    total_estimated_cost_lakhs: float
    total_expected_beneficiaries: int
    sector_distribution: Dict[str, int]
