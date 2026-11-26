from sqlalchemy import Column, Integer, String, Float, Text, DateTime
from datetime import datetime
from backend.app.database import Base

class OptimizationRun(Base):
    __tablename__ = "optimization_runs"

    id = Column(Integer, primary_key=True, index=True)
    run_name = Column(String(120), nullable=False)
    total_budget_inr = Column(Float, nullable=False)
    taluka_filter = Column(String(100), default="All")
    sector_weights = Column(Text, nullable=False) # JSON encoded string
    villages_funded_count = Column(Integer, default=0)
    total_benefit_score = Column(Float, default=0.0)
    allocation_details = Column(Text, nullable=False) # JSON encoded string
    created_at = Column(DateTime, default=datetime.utcnow)
