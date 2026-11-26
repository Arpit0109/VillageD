from sqlalchemy import Column, Integer, String, Float, Text, DateTime, ForeignKey
from datetime import datetime
from backend.app.database import Base


class GeneratedReport(Base):
    __tablename__ = "generated_reports"

    id = Column(Integer, primary_key=True, index=True)
    report_title = Column(String(200), nullable=False)
    village_id = Column(Integer, ForeignKey("villages.id"), nullable=True)
    village_name = Column(String(100), nullable=True)
    taluka_name = Column(String(100), nullable=True)
    sector = Column(String(50), default="All")
    time_period = Column(String(50), default="FY 2024-25")
    budget_scenario = Column(String(50), default="₹50 Lakh Baseline")
    report_metadata_json = Column(Text, nullable=True)
    report_data_json = Column(Text, nullable=False)
    pdf_path = Column(String(255), nullable=True)
    excel_path = Column(String(255), nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
