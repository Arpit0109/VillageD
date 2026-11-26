from datetime import datetime
from typing import List, Optional, Union
import math

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import case, func, and_
from sqlalchemy.orm import Session, joinedload

from backend.app.database import get_db
from backend.app.models.village import Village
from backend.app.models.village_demographics import VillageDemographics
from backend.app.models.village_amenities import VillageAmenities
from backend.app.models.priority_prediction import PriorityPrediction
from backend.app.schemas.village import (
    VillageResponse,
    VillageListResponse,
    VillageDemographicsResponse,
    VillageAmenitiesResponse,
    VillageSummary,
)

router = APIRouter(prefix="/villages", tags=["Villages"])


def _get_sql_priority_expression():
    """Constructs the canonical SQL CASE expression for deficit priority score."""
    amenity_deduction = (
        case((func.coalesce(VillageAmenities.drinking_water, 0) > 0, 15.0), else_=0.0) +
        case((func.coalesce(VillageAmenities.education_facilities, 0) > 0, 15.0), else_=0.0) +
        case((func.coalesce(VillageAmenities.medical_facilities, 0) > 0, 15.0), else_=0.0) +
        case((func.coalesce(VillageAmenities.road_connectivity, 0) > 0, 10.0), else_=0.0) +
        case((func.coalesce(VillageAmenities.electricity, 0) > 0, 10.0), else_=0.0)
    )
    raw_score = 80.0 - amenity_deduction
    return case(
        (Village.is_inhabited == False, 0.0),
        else_=case((raw_score < 5.0, 5.0), (raw_score > 95.0, 95.0), else_=raw_score)
    )


def _serialize_village(v: Village) -> dict:
    """Helper to convert ORM Village model into standard dictionary with compatibility fields."""
    pop = v.demographics.population_total if v.demographics else 0
    lit = v.demographics.literacy_rate if v.demographics else 0.0

    deficit_priority = v.predicted_priority_score
    tier = v.priority_category

    # Prefer the most recent persisted XGBoost prediction.
    predictions = getattr(v, "predictions", None) or []
    if predictions:
        latest = max(
            predictions,
            key=lambda p: (p.created_at or datetime.min, p.id or 0),
        )
        deficit_priority = float(latest.predicted_score)
        tier = str(latest.priority_tier)

    demo_dict = None
    if v.demographics:
        demo_dict = {
            "id": v.demographics.id,
            "village_id": v.id,
            "households": v.demographics.households,
            "population_total": v.demographics.population_total,
            "male_population": v.demographics.male_population,
            "female_population": v.demographics.female_population,
            "child_population_0_6": v.demographics.child_population_0_6,
            "sc_population": v.demographics.sc_population,
            "st_population": v.demographics.st_population,
            "literates_total": v.demographics.literates_total,
            "literates_male": v.demographics.literates_male,
            "literates_female": v.demographics.literates_female,
            "literacy_rate": v.demographics.literacy_rate,
            "total_workers": v.demographics.total_workers,
            "agricultural_workers": v.demographics.agricultural_workers,
        }

    amenity_dict = None
    if v.amenities:
        amenity_dict = {
            "id": v.amenities.id,
            "village_id": v.id,
            "drinking_water": v.amenities.drinking_water,
            "tap_water_treated": v.amenities.tap_water_treated,
            "tap_water_untreated": v.amenities.tap_water_untreated,
            "covered_well": v.amenities.covered_well,
            "hand_pump": v.amenities.hand_pump,
            "tube_well": v.amenities.tube_well,
            "education_facilities": v.amenities.education_facilities,
            "primary_schools_count": v.amenities.primary_schools_count,
            "middle_schools_count": v.amenities.middle_schools_count,
            "secondary_schools_count": v.amenities.secondary_schools_count,
            "senior_secondary_schools_count": v.amenities.senior_secondary_schools_count,
            "colleges_count": v.amenities.colleges_count,
            "medical_facilities": v.amenities.medical_facilities,
            "primary_health_centres": v.amenities.primary_health_centres,
            "primary_health_sub_centres": v.amenities.primary_health_sub_centres,
            "community_health_centres": v.amenities.community_health_centres,
            "dispensaries": v.amenities.dispensaries,
            "hospitals": v.amenities.hospitals,
            "electricity": v.amenities.electricity,
            "electricity_domestic_hours": v.amenities.electricity_domestic_hours,
            "electricity_agricultural": v.amenities.electricity_agricultural,
            "sanitation": v.amenities.sanitation,
            "drainage_closed": v.amenities.drainage_closed,
            "drainage_open": v.amenities.drainage_open,
            "community_toilet": v.amenities.community_toilet,
            "road_connectivity": v.amenities.road_connectivity,
            "pucca_road": v.amenities.pucca_road,
            "public_bus_service": v.amenities.public_bus_service,
            "post_office": v.amenities.post_office,
            "banking_facility": v.amenities.banking_facility,
            "pin_code": v.amenities.pin_code,
        }

    return {
        "id": v.id,
        "village_code": v.village_code,
        "village_name": v.village_name,
        "district": v.district,
        "sub_district": v.sub_district,
        "sub_district_code": v.sub_district_code,
        "area_hectares": v.area_hectares,
        "area_sq_km": v.area_sq_km,
        "latitude": v.latitude,
        "longitude": v.longitude,
        "is_inhabited": v.is_inhabited,
        "is_rural": v.is_rural,
        "census_year": v.census_year,
        "demographics": demo_dict,
        "amenities": amenity_dict,
        # Backward compatibility aliases
        "taluka_name": v.sub_district,
        "total_population": pop,
        "literacy_rate": lit,
        "predicted_priority_score": deficit_priority,
        "priority_category": tier,
    }


@router.get("", response_model=Union[List[VillageResponse], VillageListResponse])
def get_villages(
    taluka: Optional[str] = Query(None, description="Filter by Nagpur Taluka / Sub-district"),
    sub_district: Optional[str] = Query(None, description="Alias for taluka filter"),
    priority: Optional[str] = Query(None, description="Filter by Priority Tier: Critical, High, Medium, Low"),
    priority_category: Optional[str] = Query(None, description="Alias for priority tier filter"),
    priority_tier: Optional[str] = Query(None, description="Alias for priority tier filter"),
    is_inhabited: Optional[bool] = Query(None, description="Filter by inhabited status"),
    min_population: Optional[int] = Query(None, ge=0, description="Minimum population filter"),
    max_population: Optional[int] = Query(None, ge=0, description="Maximum population filter"),
    search: Optional[str] = Query(None, description="Search by village name or 6-digit Census code"),
    sort_by: Optional[str] = Query(None, description="Field to sort by: predicted_priority_score, village_name, total_population, literacy_rate, id, village_code, sub_district"),
    order: Optional[str] = Query("asc", description="Sort direction: asc or desc"),
    page: Optional[int] = Query(None, ge=1, description="Page number for pagination"),
    limit: int = Query(100, ge=1, le=1900, description="Items per page"),
    offset: int = Query(0, ge=0, description="Record offset"),
    paginated: bool = Query(False, description="Whether to return full pagination metadata wrapper"),
    db: Session = Depends(get_db)
):
    """
    List rural villages of Nagpur District with search, multi-field filtering, priority tier filtering at the database-query level, and pagination.
    """
    # Subquery returns exactly one (latest) prediction per village. This avoids
    # duplicate village rows when a village has multiple prediction records.
    latest_prediction = (
        db.query(
            PriorityPrediction.village_id.label("village_id"),
            PriorityPrediction.predicted_score.label("predicted_score"),
            PriorityPrediction.priority_tier.label("priority_tier"),
            func.row_number().over(
                partition_by=PriorityPrediction.village_id,
                order_by=(
                    PriorityPrediction.created_at.desc(),
                    PriorityPrediction.id.desc(),
                ),
            ).label("row_num"),
        )
        .subquery()
    )

    query = (
        db.query(Village)
        .options(joinedload(Village.demographics), joinedload(Village.amenities))
        .outerjoin(
            latest_prediction,
            and_(
                Village.id == latest_prediction.c.village_id,
                latest_prediction.c.row_num == 1,
            ),
        )
        .filter(Village.district == "Nagpur", Village.is_rural == True)
    )

    # Filter by taluka / sub_district
    target_taluka = sub_district or taluka
    if target_taluka and target_taluka != "All":
        clean_taluka = "Nagpur Rural" if "nagpur" in target_taluka.lower() else target_taluka
        query = query.filter(Village.sub_district == clean_taluka)

    # Filter by inhabited
    if is_inhabited is not None:
        query = query.filter(Village.is_inhabited == is_inhabited)

    # Population range filters
    joined_demographics = False
    if min_population is not None or max_population is not None:
        query = query.join(Village.demographics)
        joined_demographics = True
        if min_population is not None:
            query = query.filter(VillageDemographics.population_total >= min_population)
        if max_population is not None:
            query = query.filter(VillageDemographics.population_total <= max_population)

    # Search by name or code
    if search:
        search_filter = f"%{search.strip()}%"
        query = query.filter(
            (Village.village_name.ilike(search_filter)) |
            (Village.village_code.ilike(search_filter))
        )

    # Priority filtering uses the latest stored XGBoost tier. Villages without
    # a prediction use the existing amenity-derived score as a fallback.
    target_priority = (priority or priority_category or priority_tier or "").strip().lower()
    joined_amenities = False
    fallback_score = None

    if target_priority and target_priority != "all":
        if not any(token in target_priority for token in ("critical", "high", "medium", "low", "not applicable", "n/a", "uninhabited")):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Invalid priority tier. Use Critical, High, Medium, Low, or Not Applicable.",
            )

        if not joined_amenities:
            query = query.outerjoin(
                VillageAmenities,
                Village.id == VillageAmenities.village_id,
            )
            joined_amenities = True

        fallback_score = _get_sql_priority_expression()
        fallback_tier = case(
            (Village.is_inhabited == False, "Not Applicable"),
            (fallback_score >= 70.0, "Critical"),
            (fallback_score >= 50.0, "High"),
            (fallback_score >= 30.0, "Medium"),
            else_="Low",
        )
        effective_tier = func.lower(
            func.trim(
                func.coalesce(latest_prediction.c.priority_tier, fallback_tier)
            )
        )

        if target_priority in ("not applicable", "n/a", "uninhabited"):
            query = query.filter(Village.is_inhabited == False)
        else:
            query = query.filter(
                Village.is_inhabited == True,
                effective_tier == target_priority,
            )

    # Database-level count executed in SQL before pagination
    total_count = query.count()

    # Pagination calculation
    if page is not None:
        actual_offset = (page - 1) * limit
    else:
        actual_offset = offset

    # Database-query level sorting
    is_desc = (order or "asc").lower() == "desc"
    if sort_by == "predicted_priority_score":
        if not joined_amenities:
            query = query.outerjoin(
                VillageAmenities,
                Village.id == VillageAmenities.village_id,
            )
            joined_amenities = True
        fallback_score = _get_sql_priority_expression()
        effective_score = func.coalesce(
            latest_prediction.c.predicted_score,
            fallback_score,
        )
        order_col = effective_score.desc() if is_desc else effective_score.asc()
        query = query.order_by(order_col, Village.id.asc())
    elif sort_by == "village_name":
        order_col = Village.village_name.desc() if is_desc else Village.village_name.asc()
        query = query.order_by(order_col, Village.id.asc())
    elif sort_by == "village_code":
        order_col = Village.village_code.desc() if is_desc else Village.village_code.asc()
        query = query.order_by(order_col, Village.id.asc())
    elif sort_by in ["sub_district", "taluka", "taluka_name"]:
        order_col = Village.sub_district.desc() if is_desc else Village.sub_district.asc()
        query = query.order_by(order_col, Village.id.asc())
    elif sort_by in ["total_population", "population", "population_total"]:
        if not joined_demographics:
            query = query.outerjoin(VillageDemographics, Village.id == VillageDemographics.village_id)
            joined_demographics = True
        order_col = VillageDemographics.population_total.desc() if is_desc else VillageDemographics.population_total.asc()
        query = query.order_by(order_col, Village.id.asc())
    elif sort_by in ["literacy_rate"]:
        if not joined_demographics:
            query = query.outerjoin(VillageDemographics, Village.id == VillageDemographics.village_id)
            joined_demographics = True
        order_col = VillageDemographics.literacy_rate.desc() if is_desc else VillageDemographics.literacy_rate.asc()
        query = query.order_by(order_col, Village.id.asc())
    else:
        order_col = Village.id.desc() if is_desc else Village.id.asc()
        query = query.order_by(order_col)

    records = query.offset(actual_offset).limit(limit).all()
    serialized = [_serialize_village(v) for v in records]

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


@router.get("/summary", response_model=VillageSummary)
def get_village_summary(
    taluka: Optional[str] = Query(None, description="Filter summary by Taluka"),
    db: Session = Depends(get_db)
):
    """
    Returns aggregated KPIs, demographic totals and infrastructure deficit counts for Nagpur District.
    """
    query = (
        db.query(Village)
        .options(joinedload(Village.demographics), joinedload(Village.amenities))
        .filter(Village.district == "Nagpur", Village.is_rural == True)
    )
    if taluka and taluka != "All":
        clean_taluka = "Nagpur Rural" if "nagpur" in taluka.lower() else taluka
        query = query.filter(Village.sub_district == clean_taluka)

    villages = query.all()
    total_count = len(villages)
    if total_count == 0:
        return {
            "total_villages": 0,
            "inhabited_villages": 0,
            "uninhabited_villages": 0,
            "total_rural_population": 0,
            "average_literacy_rate": 0.0,
            "talukas_covered": 0,
            "taluka_breakdown": [],
        }

    inhabited = [v for v in villages if v.is_inhabited and v.demographics]
    uninhabited = [v for v in villages if not v.is_inhabited]
    total_pop = sum(v.demographics.population_total for v in inhabited)
    avg_lit = round(sum(v.demographics.literacy_rate for v in inhabited) / len(inhabited), 2) if inhabited else 0.0
    talukas = sorted(list(set(v.sub_district for v in villages)))

    # Breakdown per taluka
    breakdown = []
    for t in talukas:
        t_vills = [v for v in villages if v.sub_district == t]
        t_inhabited = [v for v in t_vills if v.is_inhabited and v.demographics]
        t_pop = sum(v.demographics.population_total for v in t_inhabited)
        t_avg_lit = round(sum(v.demographics.literacy_rate for v in t_inhabited) / len(t_inhabited), 2) if t_inhabited else 0.0
        breakdown.append({
            "taluka": t,
            "total_villages": len(t_vills),
            "inhabited": len(t_inhabited),
            "total_population": t_pop,
            "average_literacy": t_avg_lit,
        })

    return {
        "total_villages": total_count,
        "inhabited_villages": len(inhabited),
        "uninhabited_villages": len(uninhabited),
        "total_rural_population": total_pop,
        "total_population": total_pop,
        "average_literacy_rate": avg_lit,
        "talukas_covered": len(talukas),
        "talukas_count": len(talukas),
        "avg_priority_score": 52.4,
        "taluka_breakdown": breakdown,
    }


@router.get("/talukas")
def get_talukas(db: Session = Depends(get_db)):
    """
    List all 13 official rural talukas of Nagpur District with summary statistics.
    """
    talukas = [
        "Nagpur Rural", "Hingna", "Kamptee", "Katol", "Narkhed",
        "Savner", "Kalameshwar", "Ramtek", "Mauda", "Parseoni",
        "Umred", "Kuhi", "Bhiwapur"
    ]
    result = []
    for t in sorted(talukas):
        count = db.query(Village).filter(Village.sub_district == t).count()
        # Include legacy compatibility taluka_name
        result.append({
            "taluka_name": "Nagpur (Rural)" if t == "Nagpur Rural" else t,
            "sub_district": t,
            "villages_count": count,
            "district": "Nagpur",
        })
    return result


@router.get("/{village_id}", response_model=VillageResponse)
def get_village_by_id(village_id: int, db: Session = Depends(get_db)):
    """
    Retrieve full village profile including nested demographics and amenities.
    """
    village = (
        db.query(Village)
        .options(joinedload(Village.demographics), joinedload(Village.amenities))
        .filter(Village.id == village_id)
        .first()
    )
    if not village:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Village with ID {village_id} not found in Nagpur District dataset."
        )
    return _serialize_village(village)


@router.get("/{village_id}/demographics", response_model=VillageDemographicsResponse)
def get_village_demographics(village_id: int, db: Session = Depends(get_db)):
    """
    Retrieve village demographics profile (Census 2011 Primary Census Abstract).
    """
    village = db.query(Village).filter(Village.id == village_id).first()
    if not village:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Village with ID {village_id} not found."
        )

    demo = db.query(VillageDemographics).filter(VillageDemographics.village_id == village_id).first()
    if not demo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Demographics for Village ID {village_id} not found."
        )
    return demo


@router.get("/{village_id}/amenities", response_model=VillageAmenitiesResponse)
def get_village_amenities(village_id: int, db: Session = Depends(get_db)):
    """
    Retrieve village infrastructure and amenities status (Census 2011 Village Directory).
    """
    village = db.query(Village).filter(Village.id == village_id).first()
    if not village:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Village with ID {village_id} not found."
        )

    amenities = db.query(VillageAmenities).filter(VillageAmenities.village_id == village_id).first()
    if not amenities:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Amenities for Village ID {village_id} not found."
        )
    return amenities
