from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any
from datetime import datetime
from backend.app.schemas.optimization import SectorWeights


class ProjectModification(BaseModel):
    id: int
    name: Optional[str] = None
    estimated_cost: Optional[float] = Field(None, ge=0.0, description="Modified project cost in Lakhs INR")
    priority_score: Optional[float] = Field(None, ge=0.0, le=100.0, description="Modified priority score")
    estimated_beneficiaries: Optional[int] = Field(None, ge=0, description="Modified estimated beneficiaries")
    expected_impact: Optional[float] = Field(None, ge=0.0, le=100.0, description="Modified expected impact score")
    is_eligible: Optional[bool] = Field(None, description="Modified administrative eligibility status")


class ScenarioRunRequest(BaseModel):
    scenario_name: Optional[str] = Field(default=None, description="Name for the simulation scenario")
    description: Optional[str] = Field(default=None, description="Optional description of the policy or scenario")
    budget_lakhs: float = Field(default=50.0, ge=0.0, description="Total budget ceiling in Lakhs INR")
    project_modifications: Optional[List[ProjectModification]] = Field(
        default_factory=list,
        description="List of project-level parameter modifications (costs, priorities, beneficiaries, impact, eligibility)"
    )
    taluka_filter: Optional[str] = Field(default="All", description="Taluka filter or 'All'")
    sector_weights: Optional[SectorWeights] = None
    save_to_db: bool = Field(default=True, description="Whether to persist scenario in database")


class ScenarioProjectItem(BaseModel):
    id: int
    name: str
    village_name: str
    taluka: str
    sector: str
    estimated_cost: float
    priority_score: float
    estimated_beneficiaries: int
    expected_impact: float
    is_eligible: bool
    calculated_benefit: Optional[float] = None
    benefit_cost_ratio: Optional[float] = None
    rejection_reason: Optional[str] = None


class ScenarioResultResponse(BaseModel):
    scenario_id: Optional[int] = None
    scenario_name: str
    description: Optional[str] = None
    budget_lakhs: float
    total_cost: float
    remaining_budget: float
    budget_utilization_pct: float
    estimated_beneficiaries: int
    objective_value: float
    selected_projects_count: int
    rejected_projects_count: int
    solver_status: str
    selected_projects: List[Dict[str, Any]] = Field(default_factory=list)
    rejected_projects: List[Dict[str, Any]] = Field(default_factory=list)
    sector_breakdown: Dict[str, Any] = Field(default_factory=dict)
    modifications_applied_count: int = 0
    assumption_disclaimer: str = (
        "Note: Beneficiary counts and developmental impact scores are mathematical model estimates based on "
        "Census 2011 village demographics and documented project parameters, not guaranteed empirical outcomes."
    )
    created_at: Optional[datetime] = None


class ScenarioComparisonCard(BaseModel):
    scenario_name: str
    budget_lakhs: float
    total_cost: float
    remaining_budget: float
    budget_utilization_pct: float
    estimated_beneficiaries: int
    objective_value: float
    selected_projects_count: int
    marginal_beneficiaries_gain: Optional[int] = None
    marginal_objective_gain: Optional[float] = None


class ScenarioComparisonMatrix(BaseModel):
    scenarios: List[ScenarioComparisonCard]
    project_selection_matrix: List[Dict[str, Any]]
    assumption_disclaimer: str
