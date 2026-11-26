from sqlalchemy import Column, Integer, String, Float, DateTime
from datetime import datetime
from backend.app.database import Base


class DistrictBudget(Base):
    __tablename__ = "budgets"

    id = Column(Integer, primary_key=True, index=True)
    fiscal_year = Column(String(20), unique=True, index=True, nullable=False)  # e.g. "2026-2027"
    total_budget = Column(Float, nullable=False)  # In INR
    allocated_water = Column(Float, default=0.0)
    allocated_education = Column(Float, default=0.0)
    allocated_healthcare = Column(Float, default=0.0)
    allocated_roads = Column(Float, default=0.0)
    allocated_electricity = Column(Float, default=0.0)
    allocated_sanitation = Column(Float, default=0.0)
    unallocated_funds = Column(Float, default=0.0)
    status = Column(String(20), default="Draft", index=True)  # Draft, Approved, Executing, Closed

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
