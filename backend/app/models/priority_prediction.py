from sqlalchemy import Column, Integer, String, Float, Text, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime
from backend.app.database import Base


class PriorityPrediction(Base):
    __tablename__ = "priority_predictions"

    id = Column(Integer, primary_key=True, index=True)
    village_id = Column(Integer, ForeignKey("villages.id", ondelete="CASCADE"), nullable=False, index=True)

    model_name = Column(String(50), default="XGBoost Priority Regressor")
    model_version = Column(String(20), default="v1.0")
    predicted_score = Column(Float, nullable=False, index=True)  # 0 to 100
    priority_tier = Column(String(20), index=True, nullable=False)  # Critical, High, Medium, Low
    confidence = Column(Float, default=0.90)
    feature_contributions = Column(Text, nullable=True)  # JSON representation

    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    village = relationship("Village", back_populates="predictions")
    explanations = relationship("Explanation", back_populates="prediction", cascade="all, delete-orphan")
