from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import Optional

from backend.app.database import get_db
from backend.app.models.village import Village
from backend.app.services.gis_service import gis_service

router = APIRouter(prefix="/gis", tags=["GIS & DBSCAN Spatial Hotspots"])

@router.get("/hotspots")
def get_spatial_hotspots(
    eps_km: float = Query(12.0, ge=2.0, le=50.0, description="DBSCAN radius in kilometers"),
    min_samples: int = Query(3, ge=2, le=10, description="Minimum villages to form a cluster"),
    priority_threshold: float = Query(48.0, ge=0.0, le=100.0, description="Minimum priority score to qualify as deprived"),
    taluka: Optional[str] = Query(None, description="Taluka filter"),
    db: Session = Depends(get_db)
):
    """
    Executes DBSCAN spatial clustering over rural villages in Nagpur District.
    Identifies geographic corridors with co-located severe infrastructure deprivations.
    """
    return gis_service.detect_deprivation_hotspots(
        db=db,
        eps_km=eps_km,
        min_samples=min_samples,
        priority_threshold=priority_threshold,
        taluka_filter=taluka
    )

@router.get("/geojson")
def get_villages_geojson(
    taluka: Optional[str] = Query(None),
    priority: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    """
    Returns all rural Nagpur villages formatted as a standard GeoJSON FeatureCollection
    for Leaflet mapping layers.
    """
    query = db.query(Village).filter(Village.district == "Nagpur", Village.is_rural == True)
    if taluka and taluka != "All":
        clean_taluka = "Nagpur Rural" if "nagpur" in taluka.lower() else taluka
        query = query.filter(Village.sub_district == clean_taluka)

    villages = query.all()
    features = []
    for v in villages:
        features.append({
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": [v.longitude, v.latitude]
            },
            "properties": {
                "id": v.id,
                "code": v.village_code,
                "name": v.village_name,
                "taluka": v.taluka_name,
                "population": v.total_population,
                "priority_score": v.predicted_priority_score,
                "priority_category": v.priority_category,
                "tap_water_pct": v.tap_water_coverage_pct,
                "pucca_road": v.pucca_road_access,
                "latrine_pct": v.latrine_coverage_pct,
                "phc_dist_km": v.distance_to_phc_km,
                "domestic_hrs": v.electricity_domestic_hrs,
            }
        })

    return {
        "type": "FeatureCollection",
        "district": "Nagpur",
        "total_features": len(features),
        "features": features
    }
