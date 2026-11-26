from fastapi import APIRouter, Depends, Query, HTTPException, Path
from sqlalchemy.orm import Session
from typing import Optional, Dict, Any

from backend.app.database import get_db
from backend.app.services.gis_service import gis_service

router = APIRouter(prefix="/hotspots", tags=["GIS & Spatial DBSCAN Hotspots"])


@router.get("", response_model=None, summary="Detect Spatial Hotspots via DBSCAN")
@router.get("/", response_model=None, include_in_schema=False)
def get_spatial_hotspots(
    category: Optional[str] = Query(
        None,
        description="Sector category filter: Water, Roads, Healthcare, Electricity, Sanitation, Education, or All"
    ),
    severity: Optional[str] = Query(
        None,
        description="Grievance severity filter: Critical, High, Medium, Low, or All"
    ),
    taluka: Optional[str] = Query(
        None,
        description="Filter to a specific rural taluka within Nagpur District"
    ),
    eps_km: float = Query(
        8.0,
        ge=1.0,
        le=50.0,
        description="DBSCAN epsilon radius in kilometers (Haversine great-circle metric)"
    ),
    min_samples: int = Query(
        3,
        ge=2,
        le=500,
        description="Minimum sample points required to form a dense spatial cluster"
    ),
    target_type: str = Query(
        "complaints",
        pattern="^(complaints|villages|all)$",
        description="Spatial targets to evaluate: 'complaints', 'villages', or 'all'"
    ),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Executes DBSCAN spatial density clustering on validated Nagpur rural coordinates.
    Calculates cluster statistics (village count, centroid, radius, area in km², severity breakdown),
    generates GeoJSON FeatureCollection with buffered corridor polygons and points,
    and returns informative empty state metadata when no clusters form.
    """
    return gis_service.detect_hotspots(
        db=db,
        category=category,
        severity=severity,
        taluka=taluka,
        eps_km=eps_km,
        min_samples=min_samples,
        target_type=target_type
    )


@router.get("/{cluster_id}", response_model=None, summary="Get Single Hotspot Cluster Details")
def get_hotspot_cluster(
    cluster_id: int = Path(..., description="ID of the hotspot cluster (1-indexed)"),
    category: Optional[str] = Query(None, description="Active sector category filter"),
    severity: Optional[str] = Query(None, description="Active severity filter"),
    taluka: Optional[str] = Query(None, description="Active taluka filter"),
    eps_km: float = Query(8.0, ge=1.0, le=50.0, description="DBSCAN epsilon radius in km"),
    min_samples: int = Query(3, ge=2, le=500, description="DBSCAN minimum points"),
    target_type: str = Query("complaints", pattern="^(complaints|villages|all)$"),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Returns full details, geographic bounding box, polygon envelope, and member roster
    for a specific identified hotspot cluster.
    """
    cluster = gis_service.get_cluster_by_id(
        db=db,
        cluster_id=cluster_id,
        category=category,
        severity=severity,
        taluka=taluka,
        eps_km=eps_km,
        min_samples=min_samples,
        target_type=target_type
    )
    if not cluster:
        raise HTTPException(
            status_code=404,
            detail=f"Hotspot cluster #{cluster_id} not found under current spatial clustering parameters."
        )
    return cluster
