from pydantic import BaseModel, ConfigDict, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


class ComplaintBase(BaseModel):
    citizen_name: str = Field(default="Resident", max_length=100)
    phone_number: Optional[str] = Field(default=None, max_length=20)
    category: Optional[str] = Field(default=None, description="Complaint sector (Water, Roads, Education, Healthcare, Sanitation, Electricity). Inferred via DistilBERT if omitted.")
    raw_text: str = Field(..., min_length=3, description="Full complaint text description")
    priority: Optional[str] = Field(default=None, description="Critical, High, Medium, Low; inferred when omitted")
    status: Optional[str] = Field(default="Pending")
    assigned_department: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None


class ComplaintCreate(ComplaintBase):
    village_id: Optional[int] = Field(default=None, description="Village ID if known")
    village_name: Optional[str] = Field(default=None, description="Village name")
    taluka_name: Optional[str] = Field(default=None, description="Taluka name")


class ComplaintResponse(ComplaintBase):
    id: int
    complaint_code: str
    village_id: Optional[int] = None
    village_name: Optional[str] = None
    taluka_name: Optional[str] = None
    confidence_score: float = 0.90
    sentiment: str = "Neutral"
    created_at: datetime
    resolved_at: Optional[datetime] = None

    # Compatibility aliases
    complaint_id: Optional[str] = None
    complaint_text: Optional[str] = None
    predicted_category: Optional[str] = None
    urgency_level: Optional[str] = None
    filed_date: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class ComplaintListResponse(BaseModel):
    items: List[ComplaintResponse]
    total: int
    page: int
    limit: int
    total_pages: int

    model_config = ConfigDict(from_attributes=True)


class ComplaintClassificationRequest(BaseModel):
    text: str = Field(..., min_length=2, description="Complaint text in English, Marathi, or Hindi")
    confidence_threshold: Optional[float] = Field(default=0.50, description="Threshold below which status is flagged uncertain")
    language: Optional[str] = Field(default=None, description="Optional ISO language hint (en, mr, hi)")
    village_id: Optional[int] = None
    village_name: Optional[str] = None


class ComplaintClassificationResponse(BaseModel):
    predicted_category: str
    confidence: float
    confidence_score: float
    severity: str
    urgency_level: str
    original_text: str
    language: str
    status: str
    processing_status: str
    requires_manual_review: bool
    probabilities: Dict[str, float]
    suggested_department: str
    suggested_action: str
    detected_keywords: List[str]
    model_name: str = "DistilBERT Multilingual (distilbert-base-multilingual-cased)"

    model_config = ConfigDict(from_attributes=True)


class ComplaintOverrideRequest(BaseModel):
    category: Optional[str] = Field(default=None, description="Corrected sector category")
    priority: Optional[str] = Field(default=None, description="Corrected urgency priority (Critical, High, Medium, Low)")
    urgency_level: Optional[str] = None
    status: Optional[str] = Field(default=None, description="Status update (Pending, In_Progress, Resolved, Closed)")
    assigned_department: Optional[str] = None
    notes: Optional[str] = Field(default=None, description="Reason for officer manual override")
