from sqlalchemy import Column, Integer, String, Float, Text, DateTime, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from backend.app.database import Base


class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    project_code = Column(String(30), unique=True, index=True, nullable=False)
    village_id = Column(Integer, ForeignKey("villages.id", ondelete="CASCADE"), nullable=False, index=True)

    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    sector = Column(String(50), index=True, nullable=False)  # Water, Education, Healthcare, Roads, Electricity, Sanitation
    estimated_cost = Column(Float, nullable=False)  # In INR (₹)
    allocated_budget = Column(Float, default=0.0)
    
    # Priority & Impact Metrics
    priority = Column(Integer, default=3, index=True)  # Priority level (1–5)
    priority_score = Column(Float, default=50.0, index=True)  # Legacy & composite score (0–100)
    expected_impact = Column(Float, default=75.0)  # Expected Impact Score (0–100)
    duration_months = Column(Integer, default=6)  # Project Duration in months
    is_eligible = Column(Boolean, default=True, index=True)  # Project Eligibility flag
    dependencies = Column(Text, default="[]")  # JSON encoded list of prerequisite project IDs

    status = Column(String(30), default="Proposed", index=True)  # Proposed, Approved, In Progress, Completed, Deferred
    beneficiaries_count = Column(Integer, default=0)

    start_date = Column(DateTime, nullable=True)
    target_completion_date = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    village = relationship("Village", back_populates="projects")
    optimization_allocations = relationship("OptimizationSelectedProject", back_populates="project", cascade="all, delete-orphan")
    scenario_allocations = relationship("ScenarioSelectedProject", back_populates="project", cascade="all, delete-orphan")
