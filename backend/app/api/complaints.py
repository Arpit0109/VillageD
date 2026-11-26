from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from typing import List, Optional, Union, Dict, Any
from datetime import datetime
import math

from backend.app.database import get_db
from backend.app.models.complaint import CitizenComplaint
from backend.app.models.village import Village
from backend.app.schemas.complaint import (
    ComplaintCreate,
    ComplaintResponse,
    ComplaintListResponse,
    ComplaintClassificationRequest,
    ComplaintClassificationResponse,
    ComplaintOverrideRequest,
)
from backend.app.services.distilbert_service import distilbert_service, SECTORS, SECTOR_DEPARTMENTS

router = APIRouter(prefix="/complaints", tags=["Citizen Complaints & DistilBERT"])


def _serialize_complaint(c: CitizenComplaint) -> dict:
    return {
        "id": c.id,
        "complaint_code": c.complaint_code,
        "village_id": c.village_id,
        "village_name": c.village_name or (c.village.village_name if c.village else None),
        "taluka_name": c.taluka_name or (c.village.sub_district if c.village else None),
        "citizen_name": c.citizen_name or "Resident",
        "phone_number": c.phone_number,
        "category": c.category,
        "raw_text": c.raw_text,
        "priority": c.priority,
        "status": c.status,
        "assigned_department": c.assigned_department or SECTOR_DEPARTMENTS.get(c.category, "District Grievance Cell"),
        "confidence_score": c.confidence_score if c.confidence_score is not None else 0.90,
        "sentiment": c.sentiment or "Neutral",
        "latitude": c.latitude,
        "longitude": c.longitude,
        "created_at": c.created_at,
        "resolved_at": c.resolved_at,
        # Backward compatibility aliases
        "complaint_id": c.complaint_code,
        "complaint_text": c.raw_text,
        "predicted_category": c.category,
        "urgency_level": c.priority,
        "filed_date": c.created_at,
    }


@router.get("", response_model=Union[List[ComplaintResponse], ComplaintListResponse])
def get_complaints(
    category: Optional[str] = Query(None, description="Filter by sector category"),
    priority: Optional[str] = Query(None, description="Filter by priority (Critical, High, Medium, Low)"),
    urgency: Optional[str] = Query(None, description="Alias for priority"),
    taluka: Optional[str] = Query(None, description="Filter by sub-district / taluka"),
    status_filter: Optional[str] = Query(None, alias="status", description="Filter by status (Pending, In_Progress, Resolved, Closed)"),
    search: Optional[str] = Query(None, description="Search by complaint code or text"),
    page: Optional[int] = Query(None, ge=1, description="Page number"),
    limit: int = Query(50, ge=1, le=500, description="Items per page"),
    offset: int = Query(0, ge=0, description="Record offset"),
    paginated: bool = Query(False, description="Return full pagination wrapper"),
    db: Session = Depends(get_db)
):
    """
    List citizen grievances filed across rural Nagpur District with filtering and pagination.
    """
    query = db.query(CitizenComplaint)

    if category and category != "All":
        query = query.filter(CitizenComplaint.category.ilike(f"%{category}%"))

    target_priority = priority or urgency
    if target_priority and target_priority != "All":
        query = query.filter(CitizenComplaint.priority.ilike(f"%{target_priority}%"))

    if taluka and taluka != "All":
        query = query.filter(CitizenComplaint.taluka_name.ilike(f"%{taluka}%"))

    if status_filter and status_filter != "All":
        query = query.filter(CitizenComplaint.status.ilike(f"%{status_filter}%"))

    if search:
        search_filter = f"%{search.strip()}%"
        query = query.filter(
            (CitizenComplaint.complaint_code.ilike(search_filter)) |
            (CitizenComplaint.raw_text.ilike(search_filter))
        )

    total_count = query.count()

    if page is not None:
        actual_offset = (page - 1) * limit
    else:
        actual_offset = offset

    records = query.order_by(CitizenComplaint.id.desc()).offset(actual_offset).limit(limit).all()
    serialized = [_serialize_complaint(c) for c in records]

    if paginated or page is not None:
        total_pages = math.ceil(total_count / limit) if limit > 0 else 1
        current_page = page if page is not None else (offset // limit + 1)
        return {
            "items": serialized,
            "total": total_count,
            "page": current_page,
            "limit": limit,
            "total_pages": total_pages,
        }

    return serialized


@router.post("", response_model=ComplaintResponse, status_code=status.HTTP_201_CREATED)
def submit_complaint(payload: ComplaintCreate, db: Session = Depends(get_db)):
    """
    Submit a citizen complaint. Automatically invokes DistilBERT multilingual classification
    to categorize the issue and assign priority urgency if not explicitly provided.
    Stores classified records into PostgreSQL.
    """
    # 1. DistilBERT text classification
    text_content = payload.raw_text
    ai_result = distilbert_service.classify_text(text_content)
    
    assigned_category = payload.category or ai_result["predicted_category"]
    assigned_priority = payload.priority or ai_result["urgency_level"]
    confidence = ai_result.get("confidence", 0.90)

    # 2. Resolve village and taluka
    v_id = payload.village_id
    v_name = payload.village_name
    t_name = payload.taluka_name

    if v_id:
        v = db.query(Village).filter(Village.id == v_id).first()
        if v:
            v_name = v_name or v.village_name
            t_name = t_name or v.sub_district
    elif v_name:
        v = db.query(Village).filter(Village.village_name.ilike(v_name)).first()
        if v:
            v_id = v.id
            t_name = t_name or v.sub_district

    # Check for duplicate complaint submission
    existing_dup = db.query(CitizenComplaint).filter(
        CitizenComplaint.village_id == v_id,
        CitizenComplaint.raw_text == text_content,
        CitizenComplaint.citizen_name == (payload.citizen_name or "Resident")
    ).first()
    if existing_dup:
        return _serialize_complaint(existing_dup)

    c_count = db.query(CitizenComplaint).count() + 1
    code = f"CMP-2026-{1000 + c_count}"

    complaint_status = payload.status or ("Uncertain - Needs Review" if ai_result.get("requires_manual_review") else "Pending")

    complaint_lat = payload.latitude if payload.latitude is not None else (float(v.latitude) if v and v.latitude else 21.1458)
    complaint_lon = payload.longitude if payload.longitude is not None else (float(v.longitude) if v and v.longitude else 79.0882)

    try:
        new_complaint = CitizenComplaint(
            complaint_code=code,
            village_id=v_id,
            village_name=v_name or "Nagpur Rural",
            taluka_name=t_name or "Nagpur Rural",
            citizen_name=payload.citizen_name or "Resident",
            phone_number=payload.phone_number,
            category=assigned_category,
            raw_text=text_content,
            priority=assigned_priority,
            status=complaint_status,
            assigned_department=payload.assigned_department or ai_result.get("suggested_department"),
            confidence_score=confidence,
            sentiment="Negative" if assigned_priority in ["Critical", "High"] else "Neutral",
            latitude=complaint_lat,
            longitude=complaint_lon,
            created_at=datetime.utcnow(),
        )
        db.add(new_complaint)
        db.commit()
        db.refresh(new_complaint)
        return _serialize_complaint(new_complaint)
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to submit complaint: {str(e)}"
        )


@router.post("/classify", response_model=ComplaintClassificationResponse)
def classify_complaint_text(payload: ComplaintClassificationRequest):
    """
    Direct endpoint to run DistilBERT complaint classification on any text snippet in English, Marathi, or Hindi.
    """
    text = payload.text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Text field cannot be empty.")

    threshold = payload.confidence_threshold if payload.confidence_threshold is not None else 0.50
    result = distilbert_service.classify_text(text, confidence_threshold=threshold)
    result["original_text"] = text
    return ComplaintClassificationResponse(**result)


@router.patch("/{complaint_id}/override", response_model=ComplaintResponse)
def override_complaint_classification(
    complaint_id: int,
    payload: ComplaintOverrideRequest,
    db: Session = Depends(get_db)
):
    """
    Manual review and correction option for planning officers to override category,
    priority urgency, or status of flagged/ambiguous citizen complaints.
    """
    complaint = db.query(CitizenComplaint).filter(CitizenComplaint.id == complaint_id).first()
    if not complaint:
        raise HTTPException(status_code=404, detail=f"Complaint with ID {complaint_id} not found.")

    if payload.category:
        complaint.category = payload.category
        complaint.assigned_department = SECTOR_DEPARTMENTS.get(payload.category, complaint.assigned_department)
    
    target_prio = payload.priority or payload.urgency_level
    if target_prio:
        complaint.priority = target_prio

    if payload.status:
        complaint.status = payload.status
    else:
        # If previously uncertain and officer overrides, mark verified
        if "Uncertain" in (complaint.status or ""):
            complaint.status = "Verified by Officer"

    if payload.assigned_department:
        complaint.assigned_department = payload.assigned_department

    # High confidence since human officer verified it
    complaint.confidence_score = 1.0

    try:
        db.commit()
        db.refresh(complaint)
        return _serialize_complaint(complaint)
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to update complaint: {str(e)}")


@router.get("/metrics")
def get_complaint_model_metrics():
    """
    Returns authentic training evaluation metrics for the multilingual DistilBERT model.
    """
    return distilbert_service.get_metrics()


@router.get("/summary")
def get_complaints_summary(db: Session = Depends(get_db)):
    """
    Returns sector-wise grievance counts and urgency breakdown.
    """
    complaints = db.query(CitizenComplaint).all()
    total = len(complaints)

    sector_counts = {s: 0 for s in SECTORS}
    urgency_counts = {"Critical": 0, "High": 0, "Medium": 0, "Low": 0}
    status_counts = {"Pending": 0, "In_Progress": 0, "Resolved": 0, "Closed": 0, "Uncertain": 0}

    for c in complaints:
        cat = c.category
        if cat in sector_counts:
            sector_counts[cat] += 1
        elif "Water" in cat:
            sector_counts["Water"] += 1
        elif "Road" in cat:
            sector_counts["Roads"] += 1
        elif "Electr" in cat:
            sector_counts["Electricity"] += 1
        elif "Sanit" in cat:
            sector_counts["Sanitation"] += 1
        elif "Health" in cat:
            sector_counts["Healthcare"] += 1
        elif "Edu" in cat:
            sector_counts["Education"] += 1

        prio = c.priority
        if prio in urgency_counts:
            urgency_counts[prio] += 1

        st = c.status
        if st in status_counts:
            status_counts[st] += 1
        elif "Uncertain" in (st or ""):
            status_counts["Uncertain"] += 1
        elif st == "Open":
            status_counts["Pending"] += 1

    return {
        "total_complaints": total,
        "sector_breakdown": sector_counts,
        "urgency_breakdown": urgency_counts,
        "status_breakdown": status_counts,
    }
