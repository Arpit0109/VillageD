import pytest
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.services.gis_service import is_valid_nagpur_coordinate, NAGPUR_BOUNDS

client = TestClient(app)


def test_coordinate_validation_boundary_checks():
    """
    Verify that coordinate validator strictly verifies Nagpur District rural bounding box
    and excludes out-of-district or invalid records without crashing.
    """
    # Valid Nagpur rural coordinates
    assert is_valid_nagpur_coordinate(21.1458, 79.0882) is True  # Nagpur district center
    assert is_valid_nagpur_coordinate(21.35, 78.85) is True     # Kalameshwar/Savner
    assert is_valid_nagpur_coordinate(20.85, 79.35) is True     # Umred/Kuhi

    # Out-of-bounds coordinates (Mumbai, Delhi, London, Equator)
    assert is_valid_nagpur_coordinate(18.92, 72.83) is False    # Mumbai
    assert is_valid_nagpur_coordinate(28.61, 77.20) is False    # New Delhi
    assert is_valid_nagpur_coordinate(51.5074, -0.1278) is False# London
    assert is_valid_nagpur_coordinate(0.0, 0.0) is False        # Null Island

    # Null, None, NaN, string checks
    assert is_valid_nagpur_coordinate(None, 79.0) is False
    assert is_valid_nagpur_coordinate(21.0, None) is False
    assert is_valid_nagpur_coordinate(float("nan"), 79.0) is False
    assert is_valid_nagpur_coordinate("invalid", "coords") is False


def test_get_hotspots_default_parameters():
    """
    Test GET /api/hotspots returns spatial clusters, statistics, GeoJSON,
    and metadata adhering to Haversine DBSCAN requirements.
    """
    response = client.get("/api/hotspots")
    assert response.status_code == 200
    data = response.json()

    assert "clusters_count" in data
    assert "total_points_evaluated" in data
    assert "clustered_points_count" in data
    assert "noise_points_count" in data
    assert "invalid_records_excluded" in data
    assert "sector_breakdown" in data
    assert "clusters" in data
    assert "geojson" in data
    assert "distance_parameters" in data
    assert "data_origin_notice" in data
    assert "empty_state" in data

    # Distance parameters documentation
    params = data["distance_parameters"]
    assert "haversine" in params["metric"].lower()
    assert params["eps_km"] == 8.0
    assert params["min_samples"] == 3
    assert "parameter_rationale" in params

    # Points evaluated and clusters formed
    assert data["total_points_evaluated"] >= 100
    assert data["clusters_count"] >= 1
    assert data["clustered_points_count"] > 0
    assert data["invalid_records_excluded"] >= 0

    # Verify origin notice distinguishing complaints from centroids
    assert "complaint_location" in data["data_origin_notice"]
    assert "village_centroid" in data["data_origin_notice"]


def test_get_hotspots_sector_filtering():
    """Test sector-specific hotspot detection (Water, Roads, Healthcare)."""
    # Water Sector
    res_water = client.get("/api/hotspots?category=Water")
    assert res_water.status_code == 200
    d_water = res_water.json()
    assert d_water["clusters_count"] >= 1
    for c in d_water["clusters"]:
        assert c["sector"] == "Water"

    # Roads Sector
    res_roads = client.get("/api/hotspots?category=Roads")
    assert res_roads.status_code == 200
    d_roads = res_roads.json()
    assert d_roads["clusters_count"] >= 1
    for c in d_roads["clusters"]:
        assert c["sector"] == "Roads"


def test_get_hotspot_by_id_and_404():
    """Test retrieving a single cluster by ID and proper 404 for non-existent cluster."""
    # Existing cluster 1
    response = client.get("/api/hotspots/1")
    assert response.status_code == 200
    cluster = response.json()

    assert cluster["cluster_id"] == 1
    assert "name" in cluster
    assert "sector" in cluster
    assert "centroid" in cluster
    assert "latitude" in cluster["centroid"]
    assert "longitude" in cluster["centroid"]
    assert "radius_km" in cluster
    assert "area_sq_km" in cluster
    assert "villages" in cluster
    assert len(cluster["villages"]) >= 1
    assert "recommended_action" in cluster
    assert "points" in cluster
    assert len(cluster["points"]) >= 3

    # Non-existent cluster 999
    response_404 = client.get("/api/hotspots/999")
    assert response_404.status_code == 404


def test_geojson_feature_collection_integrity():
    """Verify GeoJSON FeatureCollection conforms to standard RFC 7946 format."""
    response = client.get("/api/hotspots")
    assert response.status_code == 200
    geojson = response.json()["geojson"]

    assert geojson["type"] == "FeatureCollection"
    assert "features" in geojson
    assert len(geojson["features"]) > 0

    boundary_features = [f for f in geojson["features"] if f["properties"].get("feature_type") == "hotspot_boundary"]
    point_features = [f for f in geojson["features"] if f["properties"].get("feature_type") == "point"]

    assert len(boundary_features) >= 1
    assert len(point_features) >= 100

    # Validate boundary geometry
    for b in boundary_features:
        assert b["geometry"]["type"] in ["Polygon", "MultiPolygon"]
        assert b["properties"]["area_sq_km"] > 0
        assert b["properties"]["radius_km"] > 0

    # Validate point properties and distinct origin types
    point_types = set(p["properties"].get("point_type") for p in point_features)
    assert "complaint_location" in point_types
    for pt in point_features:
        assert pt["geometry"]["type"] == "Point"
        coords = pt["geometry"]["coordinates"]
        lon, lat = coords[0], coords[1]
        assert NAGPUR_BOUNDS["min_lat"] <= lat <= NAGPUR_BOUNDS["max_lat"]
        assert NAGPUR_BOUNDS["min_lon"] <= lon <= NAGPUR_BOUNDS["max_lon"]


def test_informative_empty_state():
    """
    Verify that an impossible filter returns an informative empty state
    instead of fabricated clusters.
    """
    response = client.get("/api/hotspots?min_samples=490")
    assert response.status_code == 200
    data = response.json()

    assert data["clusters_count"] == 0
    assert len(data["clusters"]) == 0
    assert data["empty_state"]["is_empty"] is True
    assert "No spatial clusters detected" in data["empty_state"]["reason"]
    assert "suggestion" in data["empty_state"]


def test_legacy_gis_endpoints_backward_compatibility():
    """Verify that existing legacy endpoints /api/gis/hotspots and /api/gis/geojson remain functional."""
    res_hotspots = client.get("/api/gis/hotspots")
    assert res_hotspots.status_code == 200
    d_hotspots = res_hotspots.json()
    assert "clusters_found" in d_hotspots
    assert "hotspots" in d_hotspots

    res_geojson = client.get("/api/gis/geojson")
    assert res_geojson.status_code == 200
    d_geojson = res_geojson.json()
    assert d_geojson["type"] == "FeatureCollection"
    assert d_geojson["district"] == "Nagpur"
    assert d_geojson["total_features"] > 1000
