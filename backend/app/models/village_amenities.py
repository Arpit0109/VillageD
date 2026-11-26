from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime
from backend.app.database import Base


class VillageAmenities(Base):
    __tablename__ = "village_amenities"

    id = Column(Integer, primary_key=True, index=True)
    village_id = Column(Integer, ForeignKey("villages.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)

    # Drinking Water
    drinking_water = Column(Integer, default=0, index=True)  # 1 = Available, 0 = Not
    tap_water_treated = Column(Integer, default=0)
    tap_water_untreated = Column(Integer, default=0)
    covered_well = Column(Integer, default=0)
    hand_pump = Column(Integer, default=0)
    tube_well = Column(Integer, default=0)

    # Education
    education_facilities = Column(Integer, default=0, index=True)
    primary_schools_count = Column(Integer, default=0)
    middle_schools_count = Column(Integer, default=0)
    secondary_schools_count = Column(Integer, default=0)
    senior_secondary_schools_count = Column(Integer, default=0)
    colleges_count = Column(Integer, default=0)

    # Healthcare
    medical_facilities = Column(Integer, default=0, index=True)
    primary_health_centres = Column(Integer, default=0)
    primary_health_sub_centres = Column(Integer, default=0)
    community_health_centres = Column(Integer, default=0)
    dispensaries = Column(Integer, default=0)
    hospitals = Column(Integer, default=0)

    # Electricity
    electricity = Column(Integer, default=0, index=True)
    electricity_domestic_hours = Column(Integer, default=12)
    electricity_agricultural = Column(Integer, default=0)

    # Sanitation
    sanitation = Column(Integer, default=0, index=True)
    drainage_closed = Column(Integer, default=0)
    drainage_open = Column(Integer, default=0)
    community_toilet = Column(Integer, default=0)

    # Roads & Connectivity
    road_connectivity = Column(Integer, default=0, index=True)
    pucca_road = Column(Integer, default=0)
    public_bus_service = Column(Integer, default=0)

    # Postal & Financial
    post_office = Column(Integer, default=0)
    banking_facility = Column(Integer, default=0)
    pin_code = Column(String(10), nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationship
    village = relationship("Village", back_populates="amenities")
