from sqlalchemy import Column, Integer, String, Float, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from backend.app.database import Base


class CitizenComplaint(Base):
    __tablename__ = "complaints"

    id = Column(Integer, primary_key=True, index=True)
    complaint_code = Column(String(30), unique=True, index=True, nullable=False)
    village_id = Column(Integer, ForeignKey("villages.id", ondelete="SET NULL"), nullable=True, index=True)
    
    # Metadata
    village_name = Column(String(100), nullable=True)
    taluka_name = Column(String(100), nullable=True)
    citizen_name = Column(String(100), default="Resident")
    phone_number = Column(String(20), nullable=True)

    # Content & Classification
    category = Column(String(50), index=True, nullable=False)  # Water, Roads, Electricity, Healthcare, Education, Sanitation
    raw_text = Column(Text, nullable=False)
    priority = Column(String(20), default="Medium", index=True)  # Critical, High, Medium, Low
    status = Column(String(30), default="Pending", index=True)  # Pending, In_Progress, Resolved, Closed
    assigned_department = Column(String(100), nullable=True)
    confidence_score = Column(Float, default=0.90)
    sentiment = Column(String(20), default="Neutral")

    # Geolocation
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    resolved_at = Column(DateTime, nullable=True)

    # Relationship
    village = relationship("Village", back_populates="complaints")

    # Compatibility properties
    @property
    def complaint_id(self):
        return self.complaint_code

    @complaint_id.setter
    def complaint_id(self, val):
        self.complaint_code = val

    @property
    def complaint_text(self):
        return self.raw_text

    @complaint_text.setter
    def complaint_text(self, val):
        self.raw_text = val

    @property
    def predicted_category(self):
        return self.category

    @predicted_category.setter
    def predicted_category(self, val):
        self.category = val

    @property
    def urgency_level(self):
        return self.priority

    @urgency_level.setter
    def urgency_level(self, val):
        self.priority = val

    @property
    def filed_date(self):
        return self.created_at
