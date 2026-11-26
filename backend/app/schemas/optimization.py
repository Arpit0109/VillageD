from pydantic import BaseModel, Field, model_validator
from typing import Dict, List, Optional, Any


class SectorWeights(BaseModel):
    water: float = Field(default=0.25, ge=0, allow_inf_nan=False)
    roads: float = Field(default=0.20, ge=0, allow_inf_nan=False)
    sanitation: float = Field(default=0.18, ge=0, allow_inf_nan=False)
    healthcare: Optional[float] = Field(default=0.17, ge=0, allow_inf_nan=False)
    health: Optional[float] = Field(default=None, ge=0, allow_inf_nan=False)
    education: float = Field(default=0.10, ge=0, allow_inf_nan=False)
    electricity: Optional[float] = Field(default=0.10, ge=0, allow_inf_nan=False)
    power: Optional[float] = Field(default=None, ge=0, allow_inf_nan=False)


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
    available_budget: Optional[float] = Field(default=None, ge=0, allow_inf_nan=False, description="Legacy budget in INR or Lakhs")
    total_budget_lakhs: Optional[float] = Field(default=None, ge=0, allow_inf_nan=False)
    budget_lakhs: Optional[float] = Field(default=None, ge=0, allow_inf_nan=False)
    budget_inr: Optional[float] = Field(default=None, ge=0, allow_inf_nan=False)
    village_id: Optional[int] = None
    taluka_filter: Optional[str] = "All"
    sector_filter: Optional[str] = "All"
    sector: Optional[str] = None
    min_priority: Optional[float] = Field(default=None, ge=0, le=100)
    max_projects: Optional[int] = Field(default=None, ge=1)
    sector_weights: Optional[SectorWeights] = None
    projects: Optional[List[Dict[str, Any]]] = None
    enforce_dependencies: bool = True
    enforce_mutual_exclusion: bool = False
    save_to_db: bool = True

    @model_validator(mode="after")
    def resolve_budgets(self) -> "OptimizationRequest":
        if self.budget_inr is not None:
            amount = self.budget_inr
        elif self.budget_lakhs is not None:
            amount = self.budget_lakhs * 100000.0
        elif self.total_budget_lakhs is not None:
            amount = self.total_budget_lakhs * 100000.0
        elif self.available_budget is not None:
            # Preserve the old heuristic ONLY for the ambiguous legacy field.
            amount = self.available_budget * 100000.0 if self.available_budget <= 10000.0 else self.available_budget
        else:
            amount = 5000000.0
        self.budget_inr = float(amount)
        self.available_budget = self.budget_inr
        self.budget_lakhs = self.budget_inr / 100000.0
        self.total_budget_lakhs = self.budget_lakhs
        if self.sector and (not self.sector_filter or self.sector_filter.lower() == "all"):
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
    available_budget: float
    available_budget_lakhs: float
    total_allocated_budget: float
    total_cost: float
    remaining_budget: float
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
    status: Optional[str] = None


class ScenarioComparisonRequest(BaseModel):
    budgets: Optional[List[float]] = Field(default=None, description="List of budget envelopes in INR or Lakhs")
    scenarios: Optional[List[Dict[str, Any]]] = None
    taluka: Optional[str] = "All"
    sector: Optional[str] = "All"
    min_priority: Optional[float] = None


class ScenarioComparisonResponse(BaseModel):
    comparison_cards: List[Dict[str, Any]] = Field(default_factory=list)
    charts_data: Dict[str, Any] = Field(default_factory=dict)
    summary: Dict[str, Any] = Field(default_factory=dict)


BudgetOptimizationRequest = OptimizationRequest
ProjectAllocation = VillageAllocation
BudgetOptimizationResponse = OptimizationResultResponse
