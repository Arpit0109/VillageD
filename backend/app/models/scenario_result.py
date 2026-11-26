from sqlalchemy import Column, Integer, String, Float, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from backend.app.database import Base


class ScenarioResult(Base):
    __tablename__ = "scenario_results"

    id = Column(Integer, primary_key=True, index=True)
    scenario_name = Column(String(100), index=True, nullable=False)
    description = Column(Text, nullable=True)
    baseline_budget = Column(Float, nullable=False)
    modified_budget = Column(Float, nullable=False)
    budget_delta_pct = Column(Float, default=0.0)
    
    total_cost = Column(Float, default=0.0)
    remaining_budget = Column(Float, default=0.0)
    estimated_beneficiaries = Column(Integer, default=0)
    objective_value = Column(Float, default=0.0)
    selected_projects_count = Column(Integer, default=0)
    status = Column(String(30), default="OPTIMAL")

    parameter_adjustments_json = Column(Text, nullable=True)
    projected_outcomes_json = Column(Text, nullable=True)
    comparison_metrics_json = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    selected_projects = relationship(
        "ScenarioSelectedProject",
        back_populates="scenario_result",
        cascade="all, delete-orphan"
    )


class ScenarioSelectedProject(Base):
    __tablename__ = "scenario_selected_projects"

    id = Column(Integer, primary_key=True, index=True)
    scenario_result_id = Column(Integer, ForeignKey("scenario_results.id", ondelete="CASCADE"), nullable=False, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    allocated_cost = Column(Float, nullable=False)
    benefit_score = Column(Float, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    scenario_result = relationship("ScenarioResult", back_populates="selected_projects")
    project = relationship("Project", back_populates="scenario_allocations")
