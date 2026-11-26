from sqlalchemy import Column, Integer, String, Float, Text, DateTime
from datetime import datetime
from backend.app.database import Base


class HotspotCluster(Base):
    __tablename__ = "hotspot_clusters"

    id = Column(Integer, primary_key=True, index=True)
    cluster_code = Column(String(30), unique=True, index=True, nullable=False)
    sector = Column(String(50), index=True, nullable=False)  # Water, Education, Healthcare, Roads, Electricity, Sanitation
    algorithm = Column(String(30), default="DBSCAN")
    eps_km = Column(Float, default=5.0)
    min_samples = Column(Integer, default=3)
    villages_count = Column(Integer, default=0)
    total_population = Column(Integer, default=0)
    avg_priority_score = Column(Float, default=0.0)
    center_latitude = Column(Float, nullable=True)
    center_longitude = Column(Float, nullable=True)
    talukas_involved = Column(String(255), nullable=True)
    geojson_geometry = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
