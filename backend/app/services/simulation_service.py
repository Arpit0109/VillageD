from typing import Dict, List, Any, Optional
from sqlalchemy.orm import Session
import copy

from backend.app.models.village import Village
from backend.app.services.xgboost_service import xgboost_service

class ScenarioSimulatorService:
    def simulate_village_intervention(
        self,
        db: Session,
        village_id: int,
        modifications: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Simulates infrastructure upgrades on a single village and calculates
        the resulting score reduction using the trained ML model.
        """
        village = db.query(Village).filter(Village.id == village_id).first()
        if not village:
            raise ValueError(f"Village with ID {village_id} not found.")

        # Extract current features
        current_features = {
            "tap_water_coverage_pct": float(village.tap_water_coverage_pct),
            "electricity_domestic_hrs": float(village.electricity_domestic_hrs),
            "pucca_road_access": village.pucca_road_access,
            "latrine_coverage_pct": float(village.latrine_coverage_pct),
            "distance_to_phc_km": float(village.distance_to_phc_km),
            "primary_school_count": int(village.primary_school_count),
            "literacy_rate": float(village.literacy_rate),
            "total_population": int(village.total_population),
            "distance_to_subdistrict_hq_km": float(village.distance_to_subdistrict_hq_km),
            "bus_service_available": village.bus_service_available,
            "solid_waste_management": village.solid_waste_management,
            "electricity_agri_hrs": float(village.electricity_agri_hrs),
        }

        # Apply simulated changes
        simulated_features = copy.deepcopy(current_features)
        cost_estimate_lakhs = 0.0

        if "tap_water_coverage_pct" in modifications:
            target = float(modifications["tap_water_coverage_pct"])
            diff = max(0.0, target - current_features["tap_water_coverage_pct"])
            simulated_features["tap_water_coverage_pct"] = target
            cost_estimate_lakhs += (diff / 100.0) * 22.0

        if "pucca_road_access" in modifications:
            val = bool(modifications["pucca_road_access"])
            if val and not current_features["pucca_road_access"]:
                cost_estimate_lakhs += 32.0
            simulated_features["pucca_road_access"] = val

        if "latrine_coverage_pct" in modifications:
            target = float(modifications["latrine_coverage_pct"])
            diff = max(0.0, target - current_features["latrine_coverage_pct"])
            simulated_features["latrine_coverage_pct"] = target
            cost_estimate_lakhs += (diff / 100.0) * 16.0

        if "distance_to_phc_km" in modifications:
            target = float(modifications["distance_to_phc_km"])
            simulated_features["distance_to_phc_km"] = target
            if target < current_features["distance_to_phc_km"]:
                cost_estimate_lakhs += 14.0

        if "electricity_domestic_hrs" in modifications:
            target = float(modifications["electricity_domestic_hrs"])
            simulated_features["electricity_domestic_hrs"] = target
            if target > current_features["electricity_domestic_hrs"]:
                cost_estimate_lakhs += 10.0

        if "bus_service_available" in modifications:
            val = bool(modifications["bus_service_available"])
            simulated_features["bus_service_available"] = val
            if val and not current_features["bus_service_available"]:
                cost_estimate_lakhs += 5.0

        # Model inferences
        baseline_pred = xgboost_service.predict(current_features)
        simulated_pred = xgboost_service.predict(simulated_features)

        score_reduction = round(baseline_pred["predicted_priority_score"] - simulated_pred["predicted_priority_score"], 2)

        return {
            "village_id": village.id,
            "village_name": village.village_name,
            "taluka_name": village.taluka_name,
            "population": village.total_population,
            "baseline_score": baseline_pred["predicted_priority_score"],
            "baseline_category": baseline_pred["priority_category"],
            "simulated_score": simulated_pred["predicted_priority_score"],
            "simulated_category": simulated_pred["priority_category"],
            "priority_reduction": max(0.0, score_reduction),
            "estimated_investment_lakhs": round(cost_estimate_lakhs, 2),
            "modifications_applied": modifications,
            "impact_status": "Successful Deprivation Elimination" if simulated_pred["predicted_priority_score"] < 40.0 else "Partial Improvement"
        }

    def simulate_policy_package(
        self,
        db: Session,
        taluka: Optional[str],
        policy_type: str, # "jal_jeevan_mission", "pmgsy_connectivity", "swachh_bharat", "universal_health"
        target_coverage: float = 90.0
    ) -> Dict[str, Any]:
        """
        Simulates an entire policy package across a taluka or the entire rural district.
        """
        query = db.query(Village).filter(Village.district == "Nagpur", Village.is_rural == True)
        if taluka and taluka != "All":
            clean_taluka = "Nagpur Rural" if "nagpur" in taluka.lower() else taluka
            query = query.filter(Village.sub_district == clean_taluka)

        villages = query.all()
        results = []
        total_investment = 0.0
        total_beneficiaries = 0
        score_improvements = []

        for v in villages:
            mods = {}
            if policy_type == "jal_jeevan_mission":
                if v.tap_water_coverage_pct < target_coverage:
                    mods["tap_water_coverage_pct"] = target_coverage
            elif policy_type == "pmgsy_connectivity":
                if not v.pucca_road_access:
                    mods["pucca_road_access"] = True
                if not v.bus_service_available:
                    mods["bus_service_available"] = True
            elif policy_type == "swachh_bharat":
                if v.latrine_coverage_pct < target_coverage:
                    mods["latrine_coverage_pct"] = target_coverage
            elif policy_type == "universal_health":
                if v.distance_to_phc_km > 3.0:
                    mods["distance_to_phc_km"] = 2.0

            if mods:
                sim = self.simulate_village_intervention(db, v.id, mods)
                results.append(sim)
                total_investment += sim["estimated_investment_lakhs"]
                total_beneficiaries += v.total_population
                score_improvements.append(sim["priority_reduction"])

        avg_improvement = round(float(sum(score_improvements) / max(1, len(score_improvements))), 2)

        return {
            "policy_type": policy_type,
            "taluka_scope": taluka or "Entire Nagpur Rural District",
            "villages_affected_count": len(results),
            "total_beneficiaries_reached": total_beneficiaries,
            "total_estimated_investment_lakhs": round(total_investment, 2),
            "average_priority_score_reduction": avg_improvement,
            "village_simulations": results[:20] # Top 20 preview
        }

simulation_service = ScenarioSimulatorService()
