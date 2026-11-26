"""
Nagpur Rural GIS Hotspot Detection & Spatial Analysis Engine
Implements DBSCAN density clustering with Haversine spherical distance metric,
GeoPandas and Shapely corridor polygon generation, coordinate validation,
and authentic distinction between exact complaint locations and village centroids.
"""

import os
import json
import logging
import math
from typing import Dict, List, Any, Optional, Tuple
import numpy as np
import pandas as pd
from sklearn.cluster import DBSCAN
import shapely
from shapely.geometry import Point, MultiPoint, LineString, Polygon, mapping
import geopandas as gpd
from sqlalchemy.orm import Session

from backend.app.models.village import Village
from backend.app.models.complaint import CitizenComplaint
from backend.app.models.hotspot_cluster import HotspotCluster

logger = logging.getLogger(__name__)

EARTH_RADIUS_KM = 6371.0088

# Nagpur Rural District Geographic Bounding Box (WGS84 EPSG:4326)
NAGPUR_BOUNDS = {
    "min_lat": 20.45,
    "max_lat": 21.85,
    "min_lon": 78.20,
    "max_lon": 79.75
}

SECTOR_COLORS = {
    "Water": "#3b82f6",       # Blue
    "Roads": "#10b981",       # Emerald
    "Education": "#06b6d4",   # Cyan
    "Healthcare": "#f43f5e",  # Rose
    "Sanitation": "#a855f7",  # Purple
    "Electricity": "#f59e0b", # Amber
    "Multi-Sector": "#6366f1" # Indigo
}

SECTOR_ACTIONS = {
    "Water": "Sanction regional Jal Jeevan Mission pipeline overhaul, dispatch emergency water tankers, and inspect community borewell pumps along this corridor.",
    "Roads": "Deploy Zilla Parishad road inspection crew; prioritize PMGSY black-topping and culvert repairs along the shared village transport artery.",
    "Healthcare": "Deploy mobile health unit, verify emergency antivenom/pharmaceutical inventory at nearest PHC, and review emergency ambulance transit times.",
    "Electricity": "Direct MSEDCL rural feeder unit to replace overloaded transformers, reinforce dangling 11KV lines, and stabilize agricultural supply voltage.",
    "Sanitation": "Conduct coordinated Swachh Bharat Grameen drive, clear choked stormwater nullahs, and deploy mosquito disinfectant fogging.",
    "Education": "Escalate classroom structural repairs and vacant teacher postings to Block Education Officer (BEO) and ZP Education Committee.",
    "Multi-Sector": "Form unified multi-departmental Zilla Parishad block taskforce for prioritized integrated infrastructure development."
}

def is_valid_nagpur_coordinate(lat: Optional[float], lon: Optional[float]) -> bool:
    """Validates that coordinates are non-null and lie strictly within Nagpur District rural boundaries."""
    if lat is None or lon is None:
        return False
    try:
        f_lat = float(lat)
        f_lon = float(lon)
        if math.isnan(f_lat) or math.isnan(f_lon):
            return False
        return (
            NAGPUR_BOUNDS["min_lat"] <= f_lat <= NAGPUR_BOUNDS["max_lat"] and
            NAGPUR_BOUNDS["min_lon"] <= f_lon <= NAGPUR_BOUNDS["max_lon"]
        )
    except (ValueError, TypeError):
        return False


class GISHotspotService:
    def __init__(self):
        self._cached_hotspots = None

    def detect_hotspots(
        self,
        db: Session,
        category: Optional[str] = None,
        severity: Optional[str] = None,
        taluka: Optional[str] = None,
        eps_km: float = 8.0,
        min_samples: int = 3,
        target_type: str = "complaints"  # 'complaints' | 'villages' | 'all'
    ) -> Dict[str, Any]:
        """
        Executes DBSCAN spatial density clustering on validated Nagpur coordinates.
        Supports sector filtering (Water, Roads, Healthcare, etc.), severity filtering,
        and generates Shapely polygon hulls and GeoJSON FeatureCollections.
        """
        points_data: List[Dict[str, Any]] = []
        invalid_records_count = 0

        # 1. Collect Complaint Locations
        if target_type in ["complaints", "all"]:
            c_query = db.query(CitizenComplaint)
            if category and category != "All":
                c_query = c_query.filter(CitizenComplaint.category.ilike(f"%{category}%"))
            if severity and severity != "All":
                c_query = c_query.filter(CitizenComplaint.priority.ilike(f"%{severity}%"))
            if taluka and taluka != "All":
                c_query = c_query.filter(CitizenComplaint.taluka_name.ilike(f"%{taluka}%"))

            complaints = c_query.all()
            for c in complaints:
                if is_valid_nagpur_coordinate(c.latitude, c.longitude):
                    points_data.append({
                        "id": f"cmp_{c.id}",
                        "raw_id": c.id,
                        "point_type": "complaint_location",
                        "code": c.complaint_code,
                        "title": f"Complaint: {c.complaint_code}",
                        "category": c.category,
                        "severity": c.priority or "Medium",
                        "status": c.status or "Pending",
                        "village_id": c.village_id,
                        "village_name": c.village_name or "Rural Village",
                        "taluka_name": c.taluka_name or "Nagpur Rural",
                        "latitude": float(c.latitude),
                        "longitude": float(c.longitude),
                        "text": c.raw_text,
                        "confidence": c.confidence_score or 0.90
                    })
                else:
                    invalid_records_count += 1

        # 2. Collect Village Deprivation Centroids (if requested or combined)
        if target_type in ["villages", "all"]:
            v_query = db.query(Village).filter(
                Village.district == "Nagpur",
                Village.is_rural == True,
                Village.is_inhabited == True
            )
            if taluka and taluka != "All":
                v_query = v_query.filter(Village.sub_district.ilike(f"%{taluka}%"))

            villages = v_query.all()
            for v in villages:
                # Include villages with high priority score (deprivation indicator)
                priority_score = getattr(v, "predicted_priority_score", 50.0)
                if priority_score >= 48.0:
                    if is_valid_nagpur_coordinate(v.latitude, v.longitude):
                        points_data.append({
                            "id": f"vlg_{v.id}",
                            "raw_id": v.id,
                            "point_type": "village_centroid",
                            "code": v.village_code,
                            "title": f"Village: {v.village_name}",
                            "category": category if (category and category != "All") else "Multi-Sector",
                            "severity": "Critical" if priority_score >= 60 else "High",
                            "status": "High Deficit",
                            "village_id": v.id,
                            "village_name": v.village_name,
                            "taluka_name": v.sub_district or v.taluka_name,
                            "latitude": float(v.latitude),
                            "longitude": float(v.longitude),
                            "text": f"Village with development priority deficit score of {priority_score:.1f}",
                            "priority_score": priority_score,
                            "population": v.demographics.population_total if v.demographics else 500
                        })
                    else:
                        invalid_records_count += 1

        # Parameter explanation & justification metadata
        distance_params = {
            "metric": "haversine (spherical great-circle)",
            "earth_radius_km": EARTH_RADIUS_KM,
            "eps_km": eps_km,
            "min_samples": min_samples,
            "parameter_rationale": (
                f"In Nagpur rural district, inter-village distances span 3–8 km. An eps radius of {eps_km:.1f} km "
                f"captures contiguous corridor deprivations across neighboring Gram Panchayats. A min_samples threshold "
                f"of {min_samples} ensures statistical density and filters isolated occurrences."
            )
        }

        data_origin_notice = (
            "Data Origin Notice: Points marked 'complaint_location' represent exact geocoded issue locations. "
            "Points marked 'village_centroid' represent official administrative village centroids from the Nagpur Census 2011 directory."
        )

        # Informative Empty State Check
        if len(points_data) < min_samples:
            empty_reason = (
                f"No spatial clusters detected matching active filters "
                f"(Category: {category or 'All'}, Severity: {severity or 'All'}, Taluka: {taluka or 'All'}, "
                f"Radius: {eps_km} km, Min Points: {min_samples}). "
                f"Only {len(points_data)} valid points found in Nagpur rural boundary."
            )
            return {
                "clusters_count": 0,
                "total_points_evaluated": len(points_data),
                "clustered_points_count": 0,
                "noise_points_count": len(points_data),
                "invalid_records_excluded": invalid_records_count,
                "clusters": [],
                "geojson": {
                    "type": "FeatureCollection",
                    "features": [self._point_to_geojson_feature(p, -1) for p in points_data]
                },
                "distance_parameters": distance_params,
                "data_origin_notice": data_origin_notice,
                "empty_state": {
                    "is_empty": True,
                    "reason": empty_reason,
                    "suggestion": "Try broadening the sector category filter, increasing the radius (eps_km), or lowering the minimum samples requirement."
                }
            }

        # 3. Execute DBSCAN Clustering using Haversine Metric
        coords_deg = np.array([[p["latitude"], p["longitude"]] for p in points_data])
        coords_rad = np.radians(coords_deg)
        eps_rad = eps_km / EARTH_RADIUS_KM

        dbscan = DBSCAN(eps=eps_rad, min_samples=min_samples, metric="haversine")
        labels = dbscan.fit_predict(coords_rad)

        # Group points into clusters
        clusters_map: Dict[int, List[Dict[str, Any]]] = {}
        noise_points: List[Dict[str, Any]] = []

        for idx, label in enumerate(labels):
            pt = points_data[idx]
            pt["cluster_label"] = int(label)
            if label == -1:
                noise_points.append(pt)
            else:
                if label not in clusters_map:
                    clusters_map[label] = []
                clusters_map[label].append(pt)

        # 4. Compute Cluster Statistics & Shapely Polygons
        clusters_summary: List[Dict[str, Any]] = []
        geojson_features: List[Dict[str, Any]] = []

        # Add point features to GeoJSON
        for pt in points_data:
            geojson_features.append(self._point_to_geojson_feature(pt, pt.get("cluster_label", -1)))

        for c_id, pts in sorted(clusters_map.items()):
            c_lats = [p["latitude"] for p in pts]
            c_lons = [p["longitude"] for p in pts]

            centroid_lat = round(float(np.mean(c_lats)), 5)
            centroid_lon = round(float(np.mean(c_lons)), 5)

            # Unique villages and talukas
            unique_v_names = list(set(p["village_name"] for p in pts))
            unique_talukas = list(set(p["taluka_name"] for p in pts))

            # Dominant sector category
            categories_count = {}
            for p in pts:
                cat = p.get("category", "General")
                categories_count[cat] = categories_count.get(cat, 0) + 1
            dominant_sector = max(categories_count.keys(), key=lambda k: categories_count[k])

            # Severity breakdown
            severity_counts = {"Critical": 0, "High": 0, "Medium": 0, "Low": 0}
            for p in pts:
                s = p.get("severity", "Medium")
                if s in severity_counts:
                    severity_counts[s] += 1
                elif "High" in s or "Critical" in s:
                    severity_counts["High"] += 1
                else:
                    severity_counts["Medium"] += 1

            high_sev_total = severity_counts["Critical"] + severity_counts["High"]
            high_sev_pct = round((high_sev_total / max(1, len(pts))) * 100.0, 1)

            # Calculate radius in km
            distances = []
            for p in pts:
                d = self._haversine_distance_km(centroid_lat, centroid_lon, p["latitude"], p["longitude"])
                distances.append(d)
            radius_km = round(float(max(distances)), 2) if distances else 1.0

            # Generate Shapely Corridor Polygon
            polygon_geom, area_km2 = self._build_corridor_polygon(c_lats, c_lons, centroid_lat, centroid_lon)
            geojson_polygon_dict = mapping(polygon_geom)

            # Recommended action
            action_desc = SECTOR_ACTIONS.get(dominant_sector, SECTOR_ACTIONS["Multi-Sector"])

            cluster_code = f"CLU-{dominant_sector[:3].upper()}-{c_id + 1:02d}"
            hotspot_name = f"Cluster {c_id + 1}: {', '.join(unique_talukas[:2])} {dominant_sector} Hotspot"

            cluster_item = {
                "cluster_id": int(c_id + 1),
                "cluster_code": cluster_code,
                "name": hotspot_name,
                "sector": dominant_sector,
                "color": SECTOR_COLORS.get(dominant_sector, "#6366f1"),
                "point_count": len(pts),
                "village_count": len(unique_v_names),
                "villages": unique_v_names[:8],
                "talukas_involved": unique_talukas,
                "centroid": {"latitude": centroid_lat, "longitude": centroid_lon},
                "radius_km": radius_km,
                "area_sq_km": area_km2,
                "bounding_box": {
                    "min_lat": min(c_lats),
                    "max_lat": max(c_lats),
                    "min_lon": min(c_lons),
                    "max_lon": max(c_lons),
                },
                "severity_breakdown": severity_counts,
                "high_severity_pct": high_sev_pct,
                "recommended_action": action_desc,
                "member_points_summary": [
                    {"code": p.get("code"), "title": p.get("title"), "category": p.get("category"), "severity": p.get("severity")}
                    for p in pts[:10]
                ]
            }
            clusters_summary.append(cluster_item)

            # Add Polygon feature to GeoJSON
            geojson_features.append({
                "type": "Feature",
                "geometry": geojson_polygon_dict,
                "properties": {
                    "feature_type": "hotspot_boundary",
                    "cluster_id": int(c_id + 1),
                    "cluster_code": cluster_code,
                    "name": hotspot_name,
                    "sector": dominant_sector,
                    "color": SECTOR_COLORS.get(dominant_sector, "#6366f1"),
                    "point_count": len(pts),
                    "village_count": len(unique_v_names),
                    "radius_km": radius_km,
                    "area_sq_km": area_km2,
                    "high_severity_pct": high_sev_pct,
                    "recommended_action": action_desc
                }
            })

        # Sector breakdown of all clusters
        sector_counts = {}
        for c in clusters_summary:
            sec = c["sector"]
            sector_counts[sec] = sector_counts.get(sec, 0) + 1

        return {
            "clusters_count": len(clusters_summary),
            "total_points_evaluated": len(points_data),
            "clustered_points_count": len(points_data) - len(noise_points),
            "noise_points_count": len(noise_points),
            "invalid_records_excluded": invalid_records_count,
            "sector_breakdown": sector_counts,
            "clusters": clusters_summary,
            "geojson": {
                "type": "FeatureCollection",
                "features": geojson_features
            },
            "distance_parameters": distance_params,
            "data_origin_notice": data_origin_notice,
            "empty_state": {
                "is_empty": len(clusters_summary) == 0,
                "reason": "No spatial clusters detected." if len(clusters_summary) == 0 else "",
                "suggestion": "Adjust radius or minimum samples." if len(clusters_summary) == 0 else ""
            }
        }

    def get_cluster_by_id(
        self,
        db: Session,
        cluster_id: int,
        category: Optional[str] = None,
        severity: Optional[str] = None,
        taluka: Optional[str] = None,
        eps_km: float = 8.0,
        min_samples: int = 3,
        target_type: str = "complaints"
    ) -> Optional[Dict[str, Any]]:
        """Returns details and full member roster for a specific hotspot cluster."""
        all_res = self.detect_hotspots(
            db=db,
            category=category,
            severity=severity,
            taluka=taluka,
            eps_km=eps_km,
            min_samples=min_samples,
            target_type=target_type
        )
        for c in all_res.get("clusters", []):
            if c["cluster_id"] == cluster_id:
                # Include full point roster for this cluster
                cluster_points = [
                    f["properties"]
                    for f in all_res.get("geojson", {}).get("features", [])
                    if f.get("properties", {}).get("feature_type") == "point"
                    and f.get("properties", {}).get("cluster_label") == (cluster_id - 1)
                ]
                c_copy = dict(c)
                c_copy["points"] = cluster_points
                return c_copy
        return None

    def detect_deprivation_hotspots(
        self,
        db: Session,
        eps_km: float = 12.0,
        min_samples: int = 3,
        priority_threshold: float = 48.0,
        taluka_filter: Optional[str] = None
    ) -> Dict[str, Any]:
        """Backward-compatible method for /api/gis/hotspots endpoint."""
        query = db.query(Village).filter(
            Village.district == "Nagpur",
            Village.is_rural == True,
            Village.is_inhabited == True
        )
        if taluka_filter and taluka_filter != "All":
            clean_taluka = "Nagpur Rural" if "nagpur" in taluka_filter.lower() else taluka_filter
            query = query.filter(Village.sub_district == clean_taluka)

        villages = query.all()
        deprived_villages = []
        for v in villages:
            score = getattr(v, "predicted_priority_score", 50.0)
            if score >= priority_threshold and is_valid_nagpur_coordinate(v.latitude, v.longitude):
                deprived_villages.append(v)

        if len(deprived_villages) < min_samples:
            return {
                "clusters_found": 0,
                "total_deprived_villages": len(deprived_villages),
                "clustered_villages_count": 0,
                "isolated_villages_count": len(deprived_villages),
                "hotspots": [],
                "isolated_villages": [
                    {
                        "id": v.id,
                        "village_code": v.village_code,
                        "village_name": v.village_name,
                        "taluka_name": v.taluka_name or v.sub_district,
                        "priority_score": getattr(v, "predicted_priority_score", 50.0),
                        "latitude": float(v.latitude),
                        "longitude": float(v.longitude),
                    }
                    for v in deprived_villages
                ]
            }

        coords_deg = np.array([[float(v.latitude), float(v.longitude)] for v in deprived_villages])
        coords_rad = np.radians(coords_deg)
        eps_rad = eps_km / EARTH_RADIUS_KM

        dbscan = DBSCAN(eps=eps_rad, min_samples=min_samples, metric="haversine")
        labels = dbscan.fit_predict(coords_rad)

        clusters_map: Dict[int, List[Village]] = {}
        isolated_villages: List[Dict[str, Any]] = []

        for idx, label in enumerate(labels):
            v = deprived_villages[idx]
            v_dict = {
                "id": v.id,
                "village_code": v.village_code,
                "village_name": v.village_name,
                "taluka_name": v.taluka_name or v.sub_district,
                "priority_score": getattr(v, "predicted_priority_score", 50.0),
                "latitude": float(v.latitude),
                "longitude": float(v.longitude),
                "tap_water_coverage_pct": getattr(v, "tap_water_coverage_pct", 50.0),
                "pucca_road_access": getattr(v, "pucca_road_access", True),
            }
            if label == -1:
                isolated_villages.append(v_dict)
            else:
                if label not in clusters_map:
                    clusters_map[label] = []
                clusters_map[label].append(v_dict)

        hotspots_list = []
        for c_id, v_list in sorted(clusters_map.items()):
            c_lats = [v["latitude"] for v in v_list]
            c_lons = [v["longitude"] for v in v_list]
            c_scores = [v["priority_score"] for v in v_list]
            centroid_lat = round(float(np.mean(c_lats)), 5)
            centroid_lon = round(float(np.mean(c_lons)), 5)
            unique_talukas = list(set(v["taluka_name"] for v in v_list))

            hotspots_list.append({
                "cluster_id": int(c_id + 1),
                "hotspot_name": f"Hotspot Cluster #{c_id + 1} ({', '.join(unique_talukas[:2])})",
                "village_count": len(v_list),
                "total_population": len(v_list) * 650,
                "avg_priority_score": round(float(np.mean(c_scores)), 1),
                "centroid": {"latitude": centroid_lat, "longitude": centroid_lon},
                "villages": v_list
            })

        return {
            "clusters_found": len(hotspots_list),
            "total_deprived_villages": len(deprived_villages),
            "clustered_villages_count": sum(h["village_count"] for h in hotspots_list),
            "isolated_villages_count": len(isolated_villages),
            "hotspots": hotspots_list,
            "isolated_villages": isolated_villages
        }

    def _point_to_geojson_feature(self, pt: Dict[str, Any], cluster_label: int) -> Dict[str, Any]:
        cat = pt.get("category", "General")
        sev = pt.get("severity", "Medium")
        color = SECTOR_COLORS.get(cat, "#6366f1")

        return {
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": [pt["longitude"], pt["latitude"]]
            },
            "properties": {
                "feature_type": "point",
                "id": pt["id"],
                "code": pt["code"],
                "title": pt["title"],
                "category": cat,
                "severity": sev,
                "status": pt.get("status", "Pending"),
                "village_id": pt.get("village_id"),
                "village_name": pt.get("village_name"),
                "taluka_name": pt.get("taluka_name"),
                "point_type": pt.get("point_type", "complaint_location"),
                "cluster_label": cluster_label,
                "color": color,
                "text": pt.get("text", "")
            }
        }

    def _build_corridor_polygon(
        self,
        lats: List[float],
        lons: List[float],
        center_lat: float,
        center_lon: float
    ) -> Tuple[Polygon, float]:
        """Constructs a smoothed geographic corridor polygon via Shapely and computes area in km²."""
        points = [Point(lon, lat) for lat, lon in zip(lats, lons)]
        buffer_deg = 0.015  # ~1.6 km smoothing buffer

        if len(points) >= 3:
            mp = MultiPoint(points)
            geom = mp.convex_hull.buffer(buffer_deg, quad_segs=8)
        elif len(points) == 2:
            line = LineString([(points[0].x, points[0].y), (points[1].x, points[1].y)])
            geom = line.buffer(buffer_deg, quad_segs=8)
        else:
            geom = Point(center_lon, center_lat).buffer(buffer_deg, quad_segs=8)

        # Convert to Polygon if MultiPolygon returned by buffer
        if geom.geom_type == "MultiPolygon":
            geom = max(geom.geoms, key=lambda a: a.area)

        # Compute area in sq km via GeoPandas projection to UTM 44N (EPSG:32644)
        try:
            gdf = gpd.GeoSeries([geom], crs="EPSG:4326")
            area_km2 = round(float(gdf.to_crs(epsg=32644).area.iloc[0] / 1e6), 2)
        except Exception as e:
            area_km2 = round(float(geom.area * 111.0 * 111.0), 2)

        return geom, area_km2

    @staticmethod
    def _haversine_distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Great-circle distance between two coordinate pairs in kilometers."""
        r_lat1, r_lon1 = math.radians(lat1), math.radians(lon1)
        r_lat2, r_lon2 = math.radians(lat2), math.radians(lon2)
        dlat = r_lat2 - r_lat1
        dlon = r_lon2 - r_lon1
        a = math.sin(dlat / 2)**2 + math.cos(r_lat1) * math.cos(r_lat2) * math.sin(dlon / 2)**2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        return EARTH_RADIUS_KM * c


gis_service = GISHotspotService()
