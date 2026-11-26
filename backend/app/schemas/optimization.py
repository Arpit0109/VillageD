from pydantic import BaseModel, Field, model_validator
from typing import Dict, List, Optional, Any, Union


class SectorWeights(BaseModel):
    water: float = 0.25
    roads: float = 0.20
    sanitation: float = 0.18
    healthcare: Optional[float] = 0.17
    health: Optional[float] = None  # alias
    education: float = 0.10
    electricity: Optional[float] = 0.10
    power: Optional[float] = None  # alias


class ProjectItem(BaseModel):
    id: int
    name: str
    village_id: Optional[int] = None
    village_name: str
    taluka: str
    sector: str
    estimated_cost: float
    estimated_cost_inr: Optional[float] = None
    priority: Optional[int] = 3
    priority_score: float
    estimated_beneficiaries: int
    expected_impact: float
    is_eligible: bool = True
    status: Optional[str] = "Proposed"
    dependencies: List[int] = Field(default_factory=list)
    calculated_benefit: Optional[float] = None
    benefit_cost_ratio: Optional[float] = None
    rejection_reason: Optional[str] = None


class OptimizationRequest(BaseModel):
    available_budget: Optional[float] = Field(default=None, ge=0, description="Available government budget (in ₹ or in Lakhs)")
    total_budget_lakhs: Optional[float] = Field(default=None, ge=0, description="Total budget ceiling in Lakhs INR")
    budget_lakhs: Optional[float] = Field(default=None, ge=0, description="Alias for total_budget_lakhs")
    budget_inr: Optional[float] = Field(default=None, ge=0, description="Explicit budget in INR (₹)")

    village_id: Optional[int] = Field(default=None, description="Filter candidate projects by specific Nagpur rural village ID")
    taluka_filter: Optional[str] = Field(default="All", description="Taluka filter (or 'All')")
    sector_filter: Optional[str] = Field(default="All", description="Development sector filter (or 'All')")
    sector: Optional[str] = Field(default=None, description="Alias for sector_filter")

    min_priority: Optional[float] = Field(default=None, ge=0, le=100, description="Minimum project priority threshold (1-5 or 0-100)")
    max_projects: Optional[int] = Field(default=None, ge=1, description="Maximum number of projects to select")

    sector_weights: Optional[SectorWeights] = None
    projects: Optional[List[Dict[str, Any]]] = None
    enforce_dependencies: bool = True
    enforce_mutual_exclusion: bool = False
    save_to_db: bool = True

    @model_validator(mode="after")
    def resolve_budgets(self) -> "OptimizationRequest":
        # Resolve budget in lakhs and INR
        # If budget > 10,000, it's provided in ₹ (e.g. 5,000,000)
        # If budget <= 10,000, it's provided in Lakhs (e.g. 50.0)
        chosen_budget = None
        if self.budget_inr is not None:
            chosen_budget = self.budget_inr
        elif self.available_budget is not None:
            chosen_budget = self.available_budget
        elif self.budget_lakhs is not None:
            chosen_budget = self.budget_lakhs * 100000.0
        elif self.total_budget_lakhs is not None:
            chosen_budget = self.total_budget_lakhs * 100000.0
        else:
            chosen_budget = 5000000.0  # Default ₹50 Lakhs

        if chosen_budget <= 10000.0:
            # Treated as Lakhs
            self.total_budget_lakhs = float(chosen_budget)
            self.budget_lakhs = float(chosen_budget)
            self.budget_inr = float(chosen_budget * 100000.0)
            self.available_budget = float(chosen_budget * 100000.0)
        else:
            # Treated as INR
            self.budget_inr = float(chosen_budget)
            self.available_budget = float(chosen_budget)
            self.total_budget_lakhs = round(chosen_budget / 100000.0, 2)
            self.budget_lakhs = self.total_budget_lakhs

        if self.sector and (self.sector_filter is None or self.sector_filter == "All"):
            self.sector_filter = self.sector

        return self


class VillageAllocation(BaseModel):
    village_id: int
    village_code: str
    village_name: str
    taluka_name: str
    population: int
    priority_score: float
    allocated_budget_lakhs: float
    recommended_interventions: List[str]
    expected_score_improvement: float
    benefit_cost_ratio: float


class OptimizationResultResponse(BaseModel):
    result_id: Optional[int] = None
    run_id: Optional[str] = None
    solver_status: str
    optimization_status: str

    available_budget: float  # In INR (₹)
    available_budget_lakhs: float
    total_allocated_budget: float  # In INR (₹)
    total_cost: float  # In Lakhs
    remaining_budget: float  # In INR (₹)
    remaining_budget_lakhs: float
    budget_utilization_pct: float

    total_selected_projects: int
    total_rejected_projects: int
    total_expected_beneficiaries: int
    estimated_beneficiaries: Optional[int] = 0
    total_estimated_benefit: float
    objective_value: float

    selected_projects: List[Dict[str, Any]] = Field(default_factory=list)
    rejected_projects: List[Dict[str, Any]] = Field(default_factory=list)
    sector_breakdown: Dict[str, float] = Field(default_factory=dict)
    charts_data: Dict[str, Any] = Field(default_factory=dict)

    # Backward compatibility
    total_budget_lakhs: Optional[float] = None
    total_allocated_lakhs: Optional[float] = None
    taluka_filter: Optional[str] = "All"
    villages_funded_count: Optional[int] = None
    total_beneficiaries: Optional[int] = None
    overall_district_impact_score: Optional[float] = None
    allocations: List[VillageAllocation] = Field(default_factory=list)
    execution_time_ms: Optional[float] = None
    selected_count: Optional[int] = None
    rejected_count: Optional[int] = None
    message: Optional[str] = None


class ScenarioComparisonRequest(BaseModel):
    budgets: Optional[List[float]] = Field(default=None, description="List of budget envelopes in INR or Lakhs")
    scenarios: Optional[List[Dict[str, Any]]] = Field(default=None, description="Detailed scenario configs")
    taluka: Optional[str] = "All"
    sector: Optional[str] = "All"
    min_priority: Optional[float] = None


class ScenarioComparisonResponse(BaseModel):
    comparison_cards: List[Dict[str, Any]] = Field(default_factory=list)
    charts_data: Dict[str, Any] = Field(default_factory=dict)
    summary: Dict[str, Any] = Field(default_factory=dict)


# Aliases
BudgetOptimizationRequest = OptimizationRequest
ProjectAllocation = VillageAllocation
BudgetOptimizationResponse = OptimizationResultResponse
