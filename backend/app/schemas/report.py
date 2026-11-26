from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any
from datetime import datetime


class ReportGenerateRequest(BaseModel):
    village_id: Optional[int] = Field(default=1, description="Village ID in Nagpur rural district")
    sector: Optional[str] = Field(default="All", description="Focus development sector (All, Water, Roads, Healthcare, Education, Sanitation, Electricity)")
    time_period: Optional[str] = Field(default="FY 2024-25", description="Planning cycle or financial year")
    budget_scenario: Optional[str] = Field(default="₹50 Lakh Baseline", description="Budget scenario envelope for project allocations")
    include_shap: bool = Field(default=True, description="Include detailed SHAP feature attribution")
    include_gis: bool = Field(default=True, description="Include DBSCAN spatial corridor analysis")
    include_scenario_comparison: bool = Field(default=True, description="Include ₹30L, ₹50L, ₹75L, ₹1 Cr comparison")
    format: Optional[str] = Field(default="json", description="Output format: 'json', 'pdf', or 'excel'")


class ReportListItem(BaseModel):
    report_id: int
    report_title: str
    village_id: Optional[int] = None
    village_name: Optional[str] = None
    taluka_name: Optional[str] = None
    sector: str
    time_period: str
    budget_scenario: str
    created_at: Optional[datetime] = None
    pdf_url: str
    excel_url: str


class ReportDetailResponse(BaseModel):
    report_id: Optional[int] = None
    report_title: str
    generation_date: str
    census_data_year: int = 2011
    data_source_information: str
    model_versions: Dict[str, str]
    assumptions_and_limitations: str
    village_profile: Dict[str, Any]
    population_details: Dict[str, Any]
    amenities_status: Dict[str, Any]
    complaint_summary: Dict[str, Any]
    ai_priority_predictions: Dict[str, Any]
    shap_explanations: Dict[str, Any]
    gis_hotspot_summary: Dict[str, Any]
    recommended_development_projects: List[Dict[str, Any]]
    budget_allocation: Dict[str, Any]
    expected_beneficiaries: Dict[str, Any]
    scenario_comparison: Dict[str, Any]
    pdf_url: Optional[str] = None
    excel_url: Optional[str] = None
