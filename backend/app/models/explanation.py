from sqlalchemy import Column, Integer, String, Float, Text, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime
from backend.app.database import Base


class Explanation(Base):
    __tablename__ = "explanations"

    id = Column(Integer, primary_key=True, index=True)
    prediction_id = Column(Integer, ForeignKey("priority_predictions.id", ondelete="CASCADE"), nullable=False, index=True)
    village_id = Column(Integer, ForeignKey("villages.id", ondelete="CASCADE"), nullable=False, index=True)

    method = Column(String(30), default="SHAP")  # SHAP, TreeSHAP
    base_value = Column(Float, default=50.0)
    top_positive_factors = Column(Text, nullable=True)  # JSON serialized list
    top_negative_factors = Column(Text, nullable=True)  # JSON serialized list
    shap_values_json = Column(Text, nullable=True)
    plain_text_summary = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationship
    prediction = relationship("PriorityPrediction", back_populates="explanations")
