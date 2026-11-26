from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func
from typing import List, Optional, Union, Dict, Any
import math
import json
from datetime import datetime, timezone

from backend.app.database import get_db
from backend.app.models.project import Project
from backend.app.models.village import Village
from backend.app.schemas.project import (
    ProjectCreate,
    ProjectUpdate,
    ProjectStatusUpdate,
    ProjectResponse,
    ProjectListResponse,
    ProjectStatisticsResponse,
)

router = APIRouter(prefix="/projects", tags=["Projects"])


def _parse_dependencies(dep_val: Any) -> List[int]:
    if isinstance(dep_val, list):
        return [int(x) for x in dep_val if str(x).isdigit()]
    if isinstance(dep_val, str) and dep_val.strip():
        try:
            parsed = json.loads(dep_val)
            if isinstance(parsed, list):
                return [int(x) for x in parsed if str(x).isdigit()]
        except Exception:
            pass
    return []


def _serialize_project(p: Project) -> dict:
    dep_list = _parse_dependencies(p.dependencies)
    cost = float(p.estimated_cost or 0.0)
    cost_lakhs = round(cost / 100000.0, 2)
    
    return {
        "id": p.id,
        "project_code": p.project_code,
        "village_id": p.village_id,
        "village_name": p.village.village_name if p.village else None,
        "taluka_name": p.village.sub_district if p.village else None,
        "sub_district": p.village.sub_district if p.village else None,
        "title": p.title,
        "description": p.description or "",
        "sector": p.sector,
        "estimated_cost": cost,
        "estimated_cost_lakhs": cost_lakhs,
        "allocated_budget": float(p.allocated_budget or 0.0),
        "priority": int(p.priority if p.priority is not None else 3),
        "priority_score": float(p.priority_score if p.priority_score is not None else 50.0),
        "expected_impact": float(p.expected_impact if p.expected_impact is not None else 75.0),
        "duration_months": int(p.duration_months if p.duration_months is not None else 6),
        "is_eligible": bool(p.is_eligible if p.is_eligible is not None else True),
        "dependencies": json.dumps(dep_list),
        "dependencies_list": dep_list,
        "status": p.status or "Proposed",
        "beneficiaries_count": int(p.beneficiaries_count or 0),
        "target_completion_date": p.target_completion_date,
        "created_at": p.created_at,
        "updated_at": p.updated_at,
    }


@router.get("/statistics", response_model=ProjectStatisticsResponse)
def get_project_statistics(db: Session = Depends(get_db)):
    """
    Get dynamic project management dashboard statistics calculated directly from database.
    """
    all_projects = db.query(Project).all()
    total = len(all_projects)

    proposed = sum(1 for p in all_projects if (p.status or "").lower() == "proposed")
    approved = sum(1 for p in all_projects if (p.status or "").lower() == "approved")
    in_progress = sum(1 for p in all_projects if (p.status or "").lower().replace("_", " ") in ["in progress", "in_progress"])
    completed = sum(1 for p in all_projects if (p.status or "").lower() == "completed")
    deferred = sum(1 for p in all_projects if (p.status or "").lower() == "deferred")

    total_cost = sum(float(p.estimated_cost or 0.0) for p in all_projects)
    total_beneficiaries = sum(int(p.beneficiaries_count or 0) for p in all_projects)

    sector_counts: Dict[str, int] = {}
    for p in all_projects:
        sec = p.sector or "Other"
        sector_counts[sec] = sector_counts.get(sec, 0) + 1

    return {
        "total_projects": total,
        "proposed_projects": proposed,
        "approved_projects": approved,
        "in_progress_projects": in_progress,
        "completed_projects": completed,
        "deferred_projects": deferred,
        "total_estimated_cost": round(total_cost, 2),
        "total_estimated_cost_lakhs": round(total_cost / 100000.0, 2),
        "total_expected_beneficiaries": total_beneficiaries,
        "sector_distribution": sector_counts,
    }


@router.get("", response_model=Union[List[ProjectResponse], ProjectListResponse])
def get_projects(
    village_id: Optional[int] = Query(None, description="Filter by Village ID"),
    taluka: Optional[str] = Query(None, description="Filter by Taluka name"),
    sector: Optional[str] = Query(None, description="Filter by Sector (Water, Education, Healthcare, Roads, Electricity, Sanitation)"),
    status_filter: Optional[str] = Query(None, alias="status", description="Filter by Status (Proposed, Approved, In Progress, Completed, Deferred)"),
    min_priority: Optional[int] = Query(None, ge=1, le=5, description="Filter by minimum priority level (1-5)"),
    search: Optional[str] = Query(None, description="Search by project title, code, or description"),
    sort_by: Optional[str] = Query(None, description="Sort field: cost, priority, impact, beneficiaries, title, id"),
    sort_order: Optional[str] = Query("desc", description="Sort order: asc or desc"),
    page: Optional[int] = Query(None, ge=1, description="Page number"),
    limit: int = Query(50, ge=1, le=500, description="Items per page"),
    offset: int = Query(0, ge=0, description="Record offset"),
    paginated: bool = Query(False, description="Return full pagination wrapper"),
    db: Session = Depends(get_db)
):
    """
    List rural development projects with comprehensive search, filters, sorting, and pagination.
    """
    query = db.query(Project).options(joinedload(Project.village))

    if village_id is not None:
        query = query.filter(Project.village_id == village_id)

    if taluka and taluka != "All":
        query = query.join(Project.village).filter(Village.sub_district == taluka)

    if sector and sector != "All":
        query = query.filter(Project.sector.ilike(f"%{sector.strip()}%"))

    if status_filter and status_filter != "All":
        clean_status = status_filter.replace("_", " ")
        query = query.filter(
            (Project.status == status_filter) |
            (Project.status == clean_status) |
            (Project.status.ilike(f"%{status_filter}%"))
        )

    if min_priority is not None:
        query = query.filter(Project.priority >= min_priority)

    if search:
        search_filter = f"%{search.strip()}%"
        query = query.filter(
            (Project.title.ilike(search_filter)) |
            (Project.project_code.ilike(search_filter)) |
            (Project.description.ilike(search_filter))
        )

    # Sorting
    descending = (sort_order or "desc").lower() == "desc"
    if sort_by == "cost":
        query = query.order_by(Project.estimated_cost.desc() if descending else Project.estimated_cost.asc())
    elif sort_by == "priority":
        query = query.order_by(Project.priority.desc() if descending else Project.priority.asc(), Project.priority_score.desc())
    elif sort_by == "impact":
        query = query.order_by(Project.expected_impact.desc() if descending else Project.expected_impact.asc())
    elif sort_by == "beneficiaries":
        query = query.order_by(Project.beneficiaries_count.desc() if descending else Project.beneficiaries_count.asc())
    elif sort_by == "title":
        query = query.order_by(Project.title.desc() if descending else Project.title.asc())
    else:
        query = query.order_by(Project.priority.desc(), Project.id.desc())

    total_count = query.count()

    if page is not None:
        actual_offset = (page - 1) * limit
    else:
        actual_offset = offset

    records = query.offset(actual_offset).limit(limit).all()
    serialized = [_serialize_project(p) for p in records]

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


@router.get("/{project_id}", response_model=ProjectResponse)
def get_project_by_id(project_id: int, db: Session = Depends(get_db)):
    """
    Retrieve project details by ID with target village context.
    """
    project = db.query(Project).options(joinedload(Project.village)).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project with ID {project_id} not found."
        )
    return _serialize_project(project)


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
def create_project(payload: ProjectCreate, db: Session = Depends(get_db)):
    """
    Create a new rural development project for a validated Nagpur village.
    """
    # 1. Validate village existence
    village = db.query(Village).filter(Village.id == payload.village_id).first()
    if not village:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Village with ID {payload.village_id} does not exist in Nagpur District."
        )

    # 2. Determine project code
    if payload.project_code:
        existing = db.query(Project).filter(Project.project_code == payload.project_code).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Project code '{payload.project_code}' already exists."
            )
        code = payload.project_code
    else:
        sector_clean = (payload.sector or "DEV").replace(" ", "").upper()
        sector_abbr = sector_clean[:3]
        count = db.query(Project).count() + 1
        code = f"PRJ-NGP-{sector_abbr}-{count:04d}"

    # Handle dependencies
    deps_json = json.dumps(_parse_dependencies(payload.dependencies))

    # Determine beneficiaries default if 0
    beneficiaries = payload.beneficiaries_count
    if not beneficiaries or beneficiaries == 0:
        if village.demographics and village.demographics.population_total:
            beneficiaries = village.demographics.population_total
        else:
            beneficiaries = 500

    try:
        new_project = Project(
            project_code=code,
            village_id=payload.village_id,
            title=payload.title.strip(),
            description=payload.description.strip() if payload.description else "",
            sector=payload.sector.strip(),
            estimated_cost=payload.estimated_cost,
            allocated_budget=payload.allocated_budget or 0.0,
            priority=payload.priority or 3,
            priority_score=payload.priority_score or (payload.priority * 20.0),
            expected_impact=payload.expected_impact or 75.0,
            duration_months=payload.duration_months or 6,
            is_eligible=payload.is_eligible if payload.is_eligible is not None else True,
            dependencies=deps_json,
            status=payload.status or "Proposed",
            beneficiaries_count=beneficiaries,
            target_completion_date=payload.target_completion_date,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )
        db.add(new_project)
        db.commit()
        db.refresh(new_project)
        return _serialize_project(new_project)
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create project: {str(e)}"
        )


@router.put("/{project_id}", response_model=ProjectResponse)
def update_project(project_id: int, payload: ProjectUpdate, db: Session = Depends(get_db)):
    """
    Update an existing rural development project.
    """
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project with ID {project_id} not found."
        )

    # If village_id updated, check existence
    if payload.village_id is not None and payload.village_id != project.village_id:
        v = db.query(Village).filter(Village.id == payload.village_id).first()
        if not v:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Village with ID {payload.village_id} does not exist."
            )
        project.village_id = payload.village_id

    if payload.title is not None:
        project.title = payload.title.strip()
    if payload.description is not None:
        project.description = payload.description.strip()
    if payload.sector is not None:
        project.sector = payload.sector.strip()
    
    if payload.estimated_cost is not None:
        project.estimated_cost = float(payload.estimated_cost)
    elif payload.estimated_cost_lakhs is not None:
        project.estimated_cost = float(payload.estimated_cost_lakhs * 100000.0)

    if payload.priority is not None:
        project.priority = payload.priority
        if payload.priority_score is None:
            project.priority_score = float(payload.priority * 20.0)
    
    if payload.priority_score is not None:
        project.priority_score = payload.priority_score

    if payload.expected_impact is not None:
        project.expected_impact = payload.expected_impact

    if payload.duration_months is not None:
        project.duration_months = payload.duration_months

    if payload.is_eligible is not None:
        project.is_eligible = payload.is_eligible

    if payload.dependencies is not None:
        project.dependencies = json.dumps(_parse_dependencies(payload.dependencies))

    if payload.status is not None:
        project.status = payload.status

    if payload.allocated_budget is not None:
        project.allocated_budget = payload.allocated_budget

    if payload.beneficiaries_count is not None:
        project.beneficiaries_count = payload.beneficiaries_count

    if payload.target_completion_date is not None:
        project.target_completion_date = payload.target_completion_date

    project.updated_at = datetime.now(timezone.utc)

    try:
        db.commit()
        db.refresh(project)
        return _serialize_project(project)
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update project: {str(e)}"
        )


@router.patch("/{project_id}/status", response_model=ProjectResponse)
def update_project_status(project_id: int, payload: ProjectStatusUpdate, db: Session = Depends(get_db)):
    """
    Quick status update endpoint (Proposed, Approved, In Progress, Completed, Deferred).
    """
    valid_statuses = ["Proposed", "Approved", "In Progress", "In_Progress", "Completed", "Deferred"]
    clean_val = payload.status.strip()
    if clean_val.lower() not in [s.lower() for s in valid_statuses]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid status '{payload.status}'. Must be one of: {', '.join(valid_statuses)}"
        )

    # Normalize to title case
    for s in valid_statuses:
        if s.lower() == clean_val.lower():
            clean_val = s.replace("_", " ")
            break

    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project with ID {project_id} not found."
        )

    project.status = clean_val
    project.updated_at = datetime.now(timezone.utc)

    try:
        db.commit()
        db.refresh(project)
        return _serialize_project(project)
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update project status: {str(e)}"
        )


@router.delete("/{project_id}")
def delete_project(project_id: int, db: Session = Depends(get_db)):
    """
    Delete a project record from the database.
    """
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project with ID {project_id} not found."
        )

    try:
        db.delete(project)
        db.commit()
        return {
            "success": True,
            "message": f"Project '{project.title}' (#{project_id}) deleted successfully.",
            "id": project_id
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete project: {str(e)}"
        )
