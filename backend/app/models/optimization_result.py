from sqlalchemy import Column, Integer, String, Float, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from backend.app.database import Base


class OptimizationResult(Base):
    __tablename__ = "optimization_results"

    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(String(50), unique=True, index=True, nullable=False)
    solver_name = Column(String(50), default="Google OR-Tools CBC/SCIP")
    total_budget = Column(Float, nullable=False)
    budget_spent = Column(Float, nullable=False)
    remaining_budget = Column(Float, default=0.0)
    budget_utilization_pct = Column(Float, default=0.0)
    projects_selected_count = Column(Integer, default=0)
    villages_impacted_count = Column(Integer, default=0)
    total_roi_score = Column(Float, default=0.0)
    selected_projects_json = Column(Text, nullable=True)
    rejected_projects_json = Column(Text, nullable=True)
    sector_breakdown_json = Column(Text, nullable=True)
    status = Column(String(20), default="OPTIMAL")  # OPTIMAL, FEASIBLE, INFEASIBLE
    execution_time_ms = Column(Float, default=0.0)

    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    selected_projects = relationship(
        "OptimizationSelectedProject",
        back_populates="optimization_result",
        cascade="all, delete-orphan"
    )


class OptimizationSelectedProject(Base):
    __tablename__ = "optimization_selected_projects"

    id = Column(Integer, primary_key=True, index=True)
    optimization_result_id = Column(Integer, ForeignKey("optimization_results.id", ondelete="CASCADE"), nullable=False, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    allocated_cost = Column(Float, nullable=False)
    benefit_score = Column(Float, nullable=False)
    selection_rank = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    optimization_result = relationship("OptimizationResult", back_populates="selected_projects")
    project = relationship("Project", back_populates="optimization_allocations")
