from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime
from backend.app.database import Base


class VillageSector(Base):
    __tablename__ = "village_sectors"

    id = Column(Integer, primary_key=True, index=True)
    village_id = Column(Integer, ForeignKey("villages.id", ondelete="CASCADE"), nullable=False, index=True)

    sector_name = Column(String(50), nullable=False, index=True)  # Water, Education, Healthcare, Roads, Electricity, Sanitation
    score = Column(Float, default=0.0)  # 0 to 100
    deficit_level = Column(String(20), default="Medium")  # Critical, High, Medium, Low
    investment_needed = Column(Float, default=0.0)  # In Lakhs INR

    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationship
    village = relationship("Village", back_populates="sectors")
