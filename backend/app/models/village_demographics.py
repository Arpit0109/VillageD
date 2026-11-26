from sqlalchemy import Column, Integer, Float, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime
from backend.app.database import Base


class VillageDemographics(Base):
    __tablename__ = "village_demographics"

    id = Column(Integer, primary_key=True, index=True)
    village_id = Column(Integer, ForeignKey("villages.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)

    households = Column(Integer, default=0)
    population_total = Column(Integer, default=0, index=True)
    male_population = Column(Integer, default=0)
    female_population = Column(Integer, default=0)
    child_population_0_6 = Column(Integer, default=0)

    # Social groups
    sc_population = Column(Integer, default=0)
    st_population = Column(Integer, default=0)

    # Literacy
    literates_total = Column(Integer, default=0)
    literates_male = Column(Integer, default=0)
    literates_female = Column(Integer, default=0)
    literacy_rate = Column(Float, default=0.0, index=True)

    # Workforce
    total_workers = Column(Integer, default=0)
    agricultural_workers = Column(Integer, default=0)

    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationship
    village = relationship("Village", back_populates="demographics")
