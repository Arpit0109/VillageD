"""
Government Officer REST Router
Provides endpoints accessible to users with the 'Officer' (or 'Administrator') role:
- Officer permissions inspection
- Executive dashboard summary
- Access points to allowed actions (viewing villages, complaints, AI analysis, optimization, reports)
"""

import logging
from typing import Dict, Any
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from backend.app.database import get_db
from backend.app.models.user import User
from backend.app.models.village import Village
from backend.app.models.complaint import CitizenComplaint
from backend.app.models.project import Project
from backend.app.models.report import GeneratedReport
from backend.app.schemas.auth import OfficerPermissionsResponse
from backend.app.core.auth import require_officer_or_admin

logger = logging.getLogger("officer_router")
router = APIRouter(prefix="/officer", tags=["Officer Operations"])


@router.get(
    "/permissions",
    response_model=OfficerPermissionsResponse,
    summary="Officer Capabilities & Permissions",
    description="Returns authorized operational capabilities for Government Planning Officers."
)
def get_officer_permissions(
    current_user: User = Depends(require_officer_or_admin),
):
    authorized = [
        "View authentic Census 2011 village demographics and amenities",
        "Submit citizen grievances and run DistilBERT NLP classification",
        "View XGBoost priority predictions and SHAP explainability attributions",
        "Run Google OR-Tools budget optimization and What-If scenario simulations",
        "Generate and download official PDF and Excel planning reports",
    ]
    restricted = [
        "Manage system users and access privileges (Administrator only)",
        "Modify official Census 2011 baseline village records (Administrator only)",
        "Delete infrastructure project proposals (Administrator only)",
        "Audit core model hyperparameters and data quality controls (Administrator only)",
    ]

    return OfficerPermissionsResponse(
        role=current_user.canonical_role,
        user_name=current_user.full_name or current_user.username,
        department=current_user.department or "Zilla Parishad Nagpur",
        authorized_actions=authorized,
        restricted_actions=restricted,
        administrative_contact="admin@nagpur.gov.in (District IT Cell)",
    )


@router.get(
    "/dashboard-summary",
    summary="Officer Dashboard Overview",
    description="Returns operational summary metrics for Government Planning Officers."
)
def get_officer_dashboard_summary(
    current_user: User = Depends(require_officer_or_admin),
    db: Session = Depends(get_db),
):
    all_villages = db.query(Village).all()
    village_count = len(all_villages)
    high_priority_count = sum(1 for v in all_villages if v.priority_category in ["High", "Critical"])
    total_complaints = db.query(CitizenComplaint).count()
    open_complaints = db.query(CitizenComplaint).filter(CitizenComplaint.status.in_(["Pending", "In_Progress"])).count()
    total_projects = db.query(Project).count()
    reports_count = db.query(GeneratedReport).count()

    return {
        "officer": {
            "name": current_user.full_name or current_user.username,
            "role": current_user.canonical_role,
            "department": current_user.department,
        },
        "rural_scope": {
            "district": "Nagpur",
            "state": "Maharashtra",
            "talukas_count": 13,
            "villages_total": village_count,
            "high_priority_villages": high_priority_count,
        },
        "grievances": {
            "total_recorded": total_complaints,
            "open_grievances": open_complaints,
        },
        "planning_and_projects": {
            "project_catalogue_size": total_projects,
            "official_reports_generated": reports_count,
        },
    }
