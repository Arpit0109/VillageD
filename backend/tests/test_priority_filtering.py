import pytest
from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)


def test_priority_tier_filtering_database_level():
    results = {}
    expected_thresholds = {
        "Critical": (70.0, 100.0),
        "High": (50.0, 69.99),
        "Medium": (30.0, 49.99),
        "Low": (0.0, 29.99),
    }

    # 1. Test all 4 tiers
    for tier, (min_score, max_score) in expected_thresholds.items():
        resp = client.get(f"/api/villages?priority={tier}&paginated=true&limit=15")
        assert resp.status_code == 200
        data = resp.json()
        results[tier] = data
        assert data["total"] > 0, f"{tier} total should be > 0"
        assert len(data["items"]) > 0

        for it in data["items"]:
            assert it["priority_category"] == tier, f"Expected {tier}, got {it['priority_category']}"
            assert it["is_inhabited"] is True, "Uninhabited village should not be in priority tier"
            score = it["predicted_priority_score"]
            if tier == "Critical":
                assert score >= 70.0, f"Critical score {score} < 70.0"
            elif tier == "High":
                assert 50.0 <= score < 70.0, f"High score {score} outside [50, 70)"
            elif tier == "Medium":
                assert 30.0 <= score < 50.0, f"Medium score {score} outside [30, 50)"
            elif tier == "Low":
                assert score < 30.0, f"Low score {score} >= 30.0"

    # 2. Verify that changing the filter actually changes the village results
    crit_ids = set(v["id"] for v in results["Critical"]["items"])
    high_ids = set(v["id"] for v in results["High"]["items"])
    med_ids = set(v["id"] for v in results["Medium"]["items"])
    low_ids = set(v["id"] for v in results["Low"]["items"])

    assert crit_ids.isdisjoint(high_ids), "Critical and High should be disjoint"
    assert crit_ids.isdisjoint(med_ids), "Critical and Medium should be disjoint"
    assert crit_ids.isdisjoint(low_ids), "Critical and Low should be disjoint"
    assert high_ids.isdisjoint(med_ids), "High and Medium should be disjoint"
    assert high_ids.isdisjoint(low_ids), "High and Low should be disjoint"
    assert med_ids.isdisjoint(low_ids), "Medium and Low should be disjoint"


def test_uninhabited_villages_scoring_and_tier():
    # Uninhabited villages must have score 0.0 and tier 'Not Applicable'
    uninhabited_resp = client.get("/api/villages?is_inhabited=false&paginated=true&limit=25")
    assert uninhabited_resp.status_code == 200
    u_data = uninhabited_resp.json()
    assert u_data["total"] == 242

    for u in u_data["items"]:
        assert u["is_inhabited"] is False
        assert u["predicted_priority_score"] == 0.0
        assert u["priority_category"] == "Not Applicable"


def test_combined_taluka_and_priority_filter():
    # Katol with Critical priority
    resp = client.get("/api/villages?taluka=Katol&priority=Critical&paginated=true")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] > 0
    for it in data["items"]:
        assert it["taluka_name"] == "Katol"
        assert it["priority_category"] == "Critical"
        assert it["predicted_priority_score"] >= 70.0


def test_sorting_by_priority_score_database_level():
    resp = client.get("/api/villages?sort_by=predicted_priority_score&order=desc&limit=10")
    assert resp.status_code == 200
    items = resp.json()
    assert len(items) == 10
    scores = [it["predicted_priority_score"] for it in items]
    assert scores == sorted(scores, reverse=True)
    # The top villages must have Critical or High priority
    assert items[0]["priority_category"] == "Critical"


def test_priority_all_restores_all_villages():
    # 'All' priority or omitted must return all 1,859 rural villages
    resp_all = client.get("/api/villages?priority=All&paginated=true&limit=10")
    assert resp_all.status_code == 200
    data_all = resp_all.json()
    assert data_all["total"] == 1859

    resp_none = client.get("/api/villages?paginated=true&limit=10")
    assert resp_none.status_code == 200
    data_none = resp_none.json()
    assert data_none["total"] == 1859


def test_combined_filters_taluka_inhabited_search_priority():
    # 1. Search + Priority
    resp = client.get("/api/villages?search=Mohgaon&priority=Critical&paginated=true")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] >= 1
    for it in data["items"]:
        assert "mohgaon" in it["village_name"].lower()
        assert it["priority_category"] == "Critical"
        assert it["predicted_priority_score"] >= 70.0

    # 2. Inhabited + Priority
    resp_inh = client.get("/api/villages?is_inhabited=true&priority=Medium&paginated=true&limit=15")
    assert resp_inh.status_code == 200
    data_inh = resp_inh.json()
    assert data_inh["total"] == 1230
    for it in data_inh["items"]:
        assert it["is_inhabited"] is True
        assert it["priority_category"] == "Medium"
        assert 30.0 <= it["predicted_priority_score"] < 50.0

    # 3. Taluka + Inhabited + Search + Priority simultaneously
    resp_multi = client.get("/api/villages?taluka=Katol&is_inhabited=true&search=a&priority=Medium&paginated=true&limit=5")
    assert resp_multi.status_code == 200
    data_multi = resp_multi.json()
    assert data_multi["total"] > 0
    for it in data_multi["items"]:
        assert it["taluka_name"] == "Katol"
        assert it["is_inhabited"] is True
        assert "a" in it["village_name"].lower() or "a" in it["village_code"].lower()
        assert it["priority_category"] == "Medium"
        assert 30.0 <= it["predicted_priority_score"] < 50.0


def test_pagination_with_priority_filter():
    # Filter by High priority (total: 70)
    # Page 1 with limit 10
    resp_p1 = client.get("/api/villages?priority=High&page=1&limit=10&paginated=true")
    assert resp_p1.status_code == 200
    data_p1 = resp_p1.json()
    assert data_p1["total"] == 70
    assert len(data_p1["items"]) == 10
    ids_p1 = [it["id"] for it in data_p1["items"]]

    # Page 2 with limit 10
    resp_p2 = client.get("/api/villages?priority=High&page=2&limit=10&paginated=true")
    assert resp_p2.status_code == 200
    data_p2 = resp_p2.json()
    assert data_p2["total"] == 70
    assert len(data_p2["items"]) == 10
    ids_p2 = [it["id"] for it in data_p2["items"]]

    # Ensure pages are distinct
    assert set(ids_p1).isdisjoint(set(ids_p2))
