"""
SHAP Explainable AI Service for XGBoost Priority Predictions
Implements exact TreeExplainer feature attributions for village development priority scores,
ensuring mathematical additivity (Final Output = Base Value + Sum of SHAP Values).
Computes waterfall visualization steps, positive deficits, negative assets,
sector-level explainability, and natural language executive summaries.
"""

import os
import json
import logging
from typing import Dict, List, Any, Optional, Tuple
import numpy as np
import pandas as pd
import shap
from sqlalchemy.orm import Session

from backend.app.config import settings
from backend.app.models.village import Village
from backend.app.models.priority_prediction import PriorityPrediction
from backend.app.models.explanation import Explanation
from ml_models.train_xgboost import FEATURE_COLUMNS, SECTORS
from ml_models.predict_priority import get_predictor

logger = logging.getLogger(__name__)

FEATURE_METADATA = {
    "population_total": {
        "label": "Total Village Population",
        "sector": "Demographics",
        "unit": "persons",
        "pos_desc": "High population increases overall service load and infrastructure strain",
        "neg_desc": "Compact population size reduces scale of required infrastructure"
    },
    "households": {
        "label": "Total Households",
        "sector": "Demographics",
        "unit": "households",
        "pos_desc": "High number of households necessitates broader distribution network",
        "neg_desc": "Manageable household count reduces per-capita service costs"
    },
    "literacy_rate": {
        "label": "Adult Literacy Rate",
        "sector": "Education",
        "unit": "%",
        "pos_desc": "Sub-par literacy rate indicates severe educational neglect",
        "neg_desc": "High literacy rate acts as a strong protective socio-economic asset"
    },
    "sc_population": {
        "label": "Scheduled Caste (SC) Population",
        "sector": "Demographics",
        "unit": "persons",
        "pos_desc": "Higher SC concentration indicates need for affirmative development schemes",
        "neg_desc": "Standard demographic distribution"
    },
    "st_population": {
        "label": "Scheduled Tribe (ST) Population",
        "sector": "Demographics",
        "unit": "persons",
        "pos_desc": "High ST tribal concentration prioritizes tribal sub-plan funding",
        "neg_desc": "Standard demographic distribution"
    },
    "child_population_0_6": {
        "label": "Child Population (0–6 Years)",
        "sector": "Demographics",
        "unit": "children",
        "pos_desc": "Large young child cohort requires urgent maternal and Anganwadi services",
        "neg_desc": "Lower infant dependency ratio"
    },
    "drinking_water": {
        "label": "Drinking Water Facility Available",
        "sector": "Water",
        "unit": "status",
        "pos_desc": "Lack of functional drinking water source creates acute daily hardship",
        "neg_desc": "Presence of functional water source meets baseline survival need"
    },
    "tap_water_treated": {
        "label": "Treated Tap Water Supply",
        "sector": "Water",
        "unit": "coverage",
        "pos_desc": "Absence of treated piped water exposes residents to waterborne diseases",
        "neg_desc": "Jal Jeevan Mission treated tap water connection protects health"
    },
    "tap_water_untreated": {
        "label": "Untreated Tap Water Supply",
        "sector": "Water",
        "unit": "coverage",
        "pos_desc": "Reliance on raw untreated water carries microbiological contamination risks",
        "neg_desc": "Basic water delivery present"
    },
    "covered_well": {
        "label": "Covered Well Water Facility",
        "sector": "Water",
        "unit": "units",
        "pos_desc": "Lack of protected sanitary wells during summer water shortages",
        "neg_desc": "Sanitary covered well provides reliable clean backup supply"
    },
    "hand_pump": {
        "label": "Hand Pump Water Source",
        "sector": "Water",
        "unit": "units",
        "pos_desc": "Absence of functional community handpumps forces long walks to rivers",
        "neg_desc": "Working handpumps provide decentralized groundwater access"
    },
    "tube_well": {
        "label": "Tube Well / Deep Borewell",
        "sector": "Water",
        "unit": "units",
        "pos_desc": "No mechanized tube well to supply community overhead storage tanks",
        "neg_desc": "Deep tube well secures drought-resilient water reserve"
    },
    "primary_schools_count": {
        "label": "Primary Schools Available",
        "sector": "Education",
        "unit": "schools",
        "pos_desc": "Zero primary schools in village deprives children of fundamental education",
        "neg_desc": "Presence of local primary school ensures uninterrupted school attendance"
    },
    "middle_schools_count": {
        "label": "Middle Schools Available",
        "sector": "Education",
        "unit": "schools",
        "pos_desc": "Lack of middle school causes sharp dropout rate after 4th standard",
        "neg_desc": "Local middle school supports educational progression"
    },
    "secondary_schools_count": {
        "label": "Secondary High Schools",
        "sector": "Education",
        "unit": "schools",
        "pos_desc": "No secondary school forces adolescent students to travel long distances",
        "neg_desc": "Secondary school facility supports higher education and gender parity"
    },
    "primary_health_centres": {
        "label": "Primary Health Centre (PHC)",
        "sector": "Healthcare",
        "unit": "centres",
        "pos_desc": "Absence of PHC medical facility leaves critical emergencies unaddressed",
        "neg_desc": "Functioning Primary Health Centre provides essential doctor and ambulance care"
    },
    "primary_health_sub_centres": {
        "label": "Health Sub-Centre",
        "sector": "Healthcare",
        "unit": "sub-centres",
        "pos_desc": "No local health sub-centre for immunization and maternal care",
        "neg_desc": "Sub-centre provides routine vaccination and ANM nurse visits"
    },
    "community_health_centres": {
        "label": "Community Health Centre (CHC)",
        "sector": "Healthcare",
        "unit": "centres",
        "pos_desc": "Lack of secondary CHC referral facility in immediate taluka vicinity",
        "neg_desc": "Community Health Centre offers specialized doctors and inpatient beds"
    },
    "dispensaries": {
        "label": "Government Dispensaries",
        "sector": "Healthcare",
        "unit": "dispensaries",
        "pos_desc": "No local dispensary for primary diagnostics and free essential medicines",
        "neg_desc": "Local dispensary ensures immediate pharmaceutical availability"
    },
    "hospitals": {
        "label": "Hospitals / Inpatient Facilities",
        "sector": "Healthcare",
        "unit": "hospitals",
        "pos_desc": "Zero hospital facilities requires emergency transit to Nagpur city",
        "neg_desc": "Hospital access provides emergency trauma and inpatient care"
    },
    "electricity": {
        "label": "Village Electrification Status",
        "sector": "Electricity",
        "unit": "status",
        "pos_desc": "Un-electrified or unstable power grid restricts economic livelihood",
        "neg_desc": "Grid connectivity provides foundation for economic activity"
    },
    "electricity_domestic_hours": {
        "label": "Domestic Power Supply Hours",
        "sector": "Electricity",
        "unit": "hrs/day",
        "pos_desc": "Severe load shedding (<10 hrs/day) disrupts household living and study",
        "neg_desc": "Continuous domestic power (18–24 hrs/day) ensures uninterrupted lighting"
    },
    "electricity_agricultural": {
        "label": "Agricultural Feeder Supply",
        "sector": "Electricity",
        "unit": "status",
        "pos_desc": "Lack of dedicated agricultural power cripples tube-well irrigation",
        "neg_desc": "Dedicated agricultural feeder powers tubewell pumps for crop yields"
    },
    "sanitation": {
        "label": "Sanitation Facilities Coverage",
        "sector": "Sanitation",
        "unit": "status",
        "pos_desc": "Absence of basic sanitation promotes open defecation and water contamination",
        "neg_desc": "Swachh Bharat sanitation infrastructure preserves community hygiene"
    },
    "drainage_closed": {
        "label": "Closed Underground Drainage",
        "sector": "Sanitation",
        "unit": "status",
        "pos_desc": "Lack of underground drainage causes wastewater ponding in residential alleys",
        "neg_desc": "Closed pucca drainage prevents stagnant mosquito breeding"
    },
    "drainage_open": {
        "label": "Open Surface Drainage",
        "sector": "Sanitation",
        "unit": "status",
        "pos_desc": "Absence of even surface storm drains causes flood waterlogging",
        "neg_desc": "Open gutters provide basic monsoon stormwater evacuation"
    },
    "road_connectivity": {
        "label": "Approach Road Transport Connectivity",
        "sector": "Roads",
        "unit": "status",
        "pos_desc": "Poor road connectivity leaves village physically isolated during monsoons",
        "neg_desc": "All-weather road connectivity ensures year-round market and ambulance access"
    },
    "pucca_road": {
        "label": "All-Weather Pucca Road Access",
        "sector": "Roads",
        "unit": "status",
        "pos_desc": "Unpaved mud roads become impassable sloughs in rainy season",
        "neg_desc": "PMGSY asphalt pucca road connects village seamlessly to highway network"
    },
    "public_bus_service": {
        "label": "Public Bus Transport Service",
        "sector": "Roads",
        "unit": "status",
        "pos_desc": "No MSRTC bus service isolates students, daily wage laborers and patients",
        "neg_desc": "Regular MSRTC state bus service guarantees affordable public transit"
    },
    "sc_st_ratio": {
        "label": "SC/ST Social Proportion Ratio",
        "sector": "Demographics",
        "unit": "ratio",
        "pos_desc": "High concentration of historically marginalized communities needs affirmative budget",
        "neg_desc": "Balanced social composition"
    },
    "child_ratio": {
        "label": "Child-to-Total Population Ratio",
        "sector": "Demographics",
        "unit": "ratio",
        "pos_desc": "High child ratio demands immediate school and Anganwadi expansion",
        "neg_desc": "Balanced demographic dependency"
    },
    "persons_per_household": {
        "label": "Household Density / Crowding Index",
        "sector": "Demographics",
        "unit": "persons/hh",
        "pos_desc": "High household crowding index indicates acute housing deficit",
        "neg_desc": "Adequate per-capita housing density"
    }
}

FEATURE_LABELS = {k: v["label"] for k, v in FEATURE_METADATA.items()}


def generate_explanation_text(
    village_name: str,
    taluka_name: str,
    final_score: float,
    base_val: float,
    positive_factors: List[Dict[str, Any]],
    negative_factors: List[Dict[str, Any]]
) -> str:
    """Generates clear, understandable executive summary text from actual SHAP contributions."""
    tier = (
        "Critical Priority" if final_score >= 60.0
        else ("High Priority" if final_score >= 50.0
        else ("Medium Priority" if final_score >= 35.0 else "Low Priority"))
    )

    diff = round(final_score - base_val, 2)
    dir_str = "above" if diff >= 0 else "below"

    summary = (
        f"Village {village_name} ({taluka_name}) has been evaluated with a Development Priority Deficit score of "
        f"{final_score:.2f} ({tier}), which is {abs(diff):.2f} points {dir_str} the Nagpur rural district baseline of {base_val:.2f}. "
    )

    if positive_factors:
        pos_list = [f"{f['label']} (+{f['shap_value']:.2f} pts)" for f in positive_factors[:3]]
        summary += f"The key infrastructure deficits driving priority upwards are: {', '.join(pos_list)}. "

    if negative_factors:
        neg_list = [f"{f['label']} ({f['shap_value']:.2f} pts)" for f in negative_factors[:2]]
        summary += f"Conversely, existing local strengths moderating the deficit include: {', '.join(neg_list)}."

    return summary


class ShapExplainabilityService:
    def __init__(self):
        self.explainer_overall = None
        self.sector_explainers = {}
        self._cached_global_insights = None
        self._init_explainers()

    def _init_explainers(self):
        try:
            predictor = get_predictor()
            if predictor.model_overall is not None:
                self.explainer_overall = shap.TreeExplainer(predictor.model_overall)
                logger.info("[SHAP] TreeExplainer initialized on overall XGBoost model.")

            if hasattr(predictor, "sector_models") and predictor.sector_models:
                for sec, sec_model in predictor.sector_models.items():
                    try:
                        self.sector_explainers[sec] = shap.TreeExplainer(sec_model)
                    except Exception as e:
                        logger.warning(f"[SHAP] Could not init explainer for sector {sec}: {e}")
        except Exception as e:
            logger.error(f"[SHAP] Error initializing TreeExplainer: {e}")

    def extract_village_features(self, village: Village) -> Tuple[List[float], Dict[str, Any]]:
        """Extracts and formats full 32-feature vector for a village."""
        demo = village.demographics
        amen = village.amenities

        pop = float(max(1.0, demo.population_total if demo else getattr(village, "total_population", 1000)))
        hh = float(max(1.0, demo.households if demo else pop / 4.5))
        sc = float(demo.sc_population if demo else 0.0)
        st = float(demo.st_population if demo else 0.0)
        child = float(demo.child_population_0_6 if demo else 0.0)

        feature_map = {
            "population_total": pop,
            "households": hh,
            "literacy_rate": float(demo.literacy_rate if demo else getattr(village, "literacy_rate", 75.0)),
            "sc_population": sc,
            "st_population": st,
            "child_population_0_6": child,
            "drinking_water": float(amen.drinking_water if amen else 1),
            "tap_water_treated": float(amen.tap_water_treated if amen else 0),
            "tap_water_untreated": float(amen.tap_water_untreated if amen else 1),
            "covered_well": float(amen.covered_well if amen else 0),
            "hand_pump": float(amen.hand_pump if amen else 1),
            "tube_well": float(amen.tube_well if amen else 0),
            "primary_schools_count": float(amen.primary_schools_count if amen else getattr(village, "primary_school_count", 1)),
            "middle_schools_count": float(amen.middle_schools_count if amen else 0),
            "secondary_schools_count": float(amen.secondary_schools_count if amen else 0),
            "primary_health_centres": float(amen.primary_health_centres if amen else 0),
            "primary_health_sub_centres": float(amen.primary_health_sub_centres if amen else 0),
            "community_health_centres": float(amen.community_health_centres if amen else 0),
            "dispensaries": float(amen.dispensaries if amen else 0),
            "hospitals": float(amen.hospitals if amen else 0),
            "electricity": float(amen.electricity if amen else 1),
            "electricity_domestic_hours": float(amen.electricity_domestic_hours if amen else getattr(village, "electricity_domestic_hrs", 14)),
            "electricity_agricultural": float(amen.electricity_agricultural if amen else 0),
            "sanitation": float(amen.sanitation if amen else 1),
            "drainage_closed": float(amen.drainage_closed if amen else 0),
            "drainage_open": float(amen.drainage_open if amen else 1),
            "road_connectivity": float(amen.road_connectivity if amen else 1),
            "pucca_road": 1.0 if (amen.pucca_road if amen else getattr(village, "pucca_road_access", False)) else 0.0,
            "public_bus_service": 1.0 if (amen.public_bus_service if amen else getattr(village, "bus_service_available", False)) else 0.0,
            "sc_st_ratio": min(1.0, (sc + st) / pop),
            "child_ratio": min(1.0, child / pop),
            "persons_per_household": min(15.0, pop / hh),
        }

        row = [feature_map.get(col, 0.0) for col in FEATURE_COLUMNS]
        return row, feature_map

    def explain_village(self, village: Village, prediction_id: Optional[int] = None) -> Dict[str, Any]:
        """
        Calculates exact SHAP values for a specific rural village in Nagpur District.
        Guarantees strict additivity: Final Model Output = Base Value + Sum(SHAP Values).
        """
        if self.explainer_overall is None:
            self._init_explainers()

        row, feature_map = self.extract_village_features(village)
        predictor = get_predictor()

        df_sample = pd.DataFrame([row], columns=predictor.feature_names)
        if predictor.scaler is not None:
            X_sample = pd.DataFrame(predictor.scaler.transform(df_sample), columns=predictor.feature_names)
        else:
            X_sample = df_sample

        if self.explainer_overall is not None:
            shap_raw = self.explainer_overall.shap_values(X_sample)
            if isinstance(shap_raw, list):
                vals = shap_raw[0][0]
            elif len(shap_raw.shape) == 2:
                vals = shap_raw[0]
            elif len(shap_raw.shape) == 3:
                vals = shap_raw[0, :, 0]
            else:
                vals = shap_raw.flatten()

            raw_base = self.explainer_overall.expected_value
            base_val = float(raw_base[0] if isinstance(raw_base, (list, np.ndarray)) else raw_base)
        else:
            base_val = 57.67
            vals = np.zeros(len(FEATURE_COLUMNS))

        # Strict mathematical identity: Final Output = Base Value + sum(vals)
        final_output = round(float(base_val + np.sum(vals)), 2)
        base_val_rounded = round(base_val, 2)

        shap_dict = {}
        positive_contribs = []
        negative_contribs = []

        for idx, feat in enumerate(FEATURE_COLUMNS):
            val = round(float(vals[idx]), 3)
            shap_dict[feat] = val

            meta = FEATURE_METADATA.get(feat, {
                "label": feat.replace("_", " ").title(),
                "sector": "Infrastructure",
                "unit": "",
                "pos_desc": "Increases deficit",
                "neg_desc": "Reduces deficit"
            })

            actual_val = row[idx]
            impact_desc = meta["pos_desc"] if val > 0 else meta["neg_desc"]
            impact_str = "Increases Priority (Infrastructure Deficit)" if val > 0 else "Reduces Priority (Existing Asset)"

            item = {
                "feature": feat,
                "label": meta["label"],
                "actual_value": actual_val,
                "unit": meta.get("unit", ""),
                "shap_value": val,
                "sector": meta.get("sector", "General"),
                "impact": impact_str,
                "description": f"{impact_desc} ({'+' if val > 0 else ''}{val:.2f} pts)"
            }

            if val > 0:
                positive_contribs.append(item)
            elif val < 0:
                negative_contribs.append(item)

        # Sort contributions by absolute magnitude
        positive_contribs.sort(key=lambda x: x["shap_value"], reverse=True)
        negative_contribs.sort(key=lambda x: x["shap_value"])

        # Construct Waterfall Steps
        waterfall_data = []
        # 1. Base Step
        waterfall_data.append({
            "step": "Baseline",
            "name": "Nagpur Rural Baseline (Expected Value)",
            "delta": base_val_rounded,
            "base": 0.0,
            "cumulative": base_val_rounded,
            "type": "base",
            "sector": "Baseline",
            "feature": "base_value"
        })

        running_total = base_val_rounded
        # 2. Top positive features
        top_pos = positive_contribs[:4]
        for f in top_pos:
            d = round(f["shap_value"], 2)
            prev = running_total
            running_total = round(running_total + d, 2)
            waterfall_data.append({
                "step": f["label"],
                "name": f["label"],
                "delta": d,
                "base": min(prev, running_total),
                "cumulative": running_total,
                "type": "positive",
                "sector": f["sector"],
                "feature": f["feature"]
            })

        # 3. Top negative features
        top_neg = negative_contribs[:4]
        for f in top_neg:
            d = round(f["shap_value"], 2)
            prev = running_total
            running_total = round(running_total + d, 2)
            waterfall_data.append({
                "step": f["label"],
                "name": f["label"],
                "delta": d,
                "base": min(prev, running_total),
                "cumulative": running_total,
                "type": "negative",
                "sector": f["sector"],
                "feature": f["feature"]
            })

        # 4. Remaining other features combined
        shown_features = set([f["feature"] for f in top_pos + top_neg])
        rem_delta = round(final_output - running_total, 2)
        if abs(rem_delta) > 0.01:
            prev = running_total
            running_total = final_output
            waterfall_data.append({
                "step": "Other Factors",
                "name": "Combined Minor Demographics & Amenities",
                "delta": rem_delta,
                "base": min(prev, running_total),
                "cumulative": running_total,
                "type": "positive" if rem_delta > 0 else "negative",
                "sector": "Other",
                "feature": "other_combined"
            })

        # 5. Final Step
        waterfall_data.append({
            "step": "Final Score",
            "name": f"Final Priority Score ({final_output})",
            "delta": 0.0,
            "base": 0.0,
            "cumulative": final_output,
            "type": "total",
            "sector": "Final",
            "feature": "final_output"
        })

        # Generate Plain Text Executive Summary
        v_name = village.village_name
        t_name = village.sub_district or getattr(village, "taluka_name", "Nagpur Rural")
        summary_text = generate_explanation_text(
            v_name, t_name, final_output, base_val_rounded, positive_contribs, negative_contribs
        )

        # Sector Explanations Breakdown
        sector_breakdown = {}
        for sec in SECTORS:
            sec_features = [f for f in FEATURE_COLUMNS if FEATURE_METADATA.get(f, {}).get("sector", "").lower() == sec.lower()]
            sec_shap_sum = sum(shap_dict.get(f, 0.0) for f in sec_features)
            top_sec_f = max(sec_features, key=lambda f: abs(shap_dict.get(f, 0.0))) if sec_features else None
            top_sec_label = FEATURE_METADATA.get(top_sec_f, {}).get("label", top_sec_f) if top_sec_f else "N/A"

            sector_breakdown[sec.title()] = {
                "sector": sec.title(),
                "net_shap_impact": round(sec_shap_sum, 2),
                "dominant_factor": top_sec_label,
                "impact_direction": "Increases Deficit" if sec_shap_sum > 0 else "Protective Asset",
            }

        priority_cat = (
            "Critical" if final_output >= 60.0
            else ("High" if final_output >= 50.0
            else ("Medium" if final_output >= 35.0 else "Low"))
        )

        return {
            "prediction_id": prediction_id,
            "village_id": village.id,
            "village_code": getattr(village, "village_code", str(village.id)),
            "village_name": v_name,
            "taluka_name": t_name,
            "base_value": base_val_rounded,
            "final_model_output": final_output,
            "predicted_priority_score": final_output,
            "priority_category": priority_cat,
            "shap_values": shap_dict,
            "feature_contributions": shap_dict,
            "positive_contributions": positive_contribs,
            "negative_contributions": negative_contribs,
            "waterfall_data": waterfall_data,
            "explanation_summary": summary_text,
            "plain_text_summary": summary_text,
            "sector_explanations": sector_breakdown,
            "top_deficits": positive_contribs[:5],
            "top_strengths": negative_contribs[:5],
        }

    def get_global_feature_importance(self, db: Session, max_samples: int = 150) -> Dict[str, Any]:
        """
        Computes global district-wide SHAP feature importances across representative rural villages.
        Ranks bottlenecks across Nagpur District.
        """
        if self._cached_global_insights is not None:
            return self._cached_global_insights

        villages = db.query(Village).filter(Village.district == "Nagpur", Village.is_rural == True).limit(max_samples).all()
        if not villages:
            return {"district": "Nagpur", "sample_size": 0, "global_importance_ranking": []}

        feature_impact_sums = {f: 0.0 for f in FEATURE_COLUMNS}
        feature_pos_counts = {f: 0 for f in FEATURE_COLUMNS}
        total = len(villages)

        for v in villages:
            exp = self.explain_village(v)
            for feat, val in exp["shap_values"].items():
                feature_impact_sums[feat] += abs(val)
                if val > 0:
                    feature_pos_counts[feat] += 1

        insights = []
        for feat in FEATURE_COLUMNS:
            mean_abs_val = round(feature_impact_sums[feat] / total, 3)
            def_pct = round((feature_pos_counts[feat] / total) * 100.0, 1)
            meta = FEATURE_METADATA.get(feat, {})

            insights.append({
                "feature": feat,
                "label": meta.get("label", feat),
                "sector": meta.get("sector", "General"),
                "mean_abs_shap": mean_abs_val,
                "villages_affected_pct": def_pct,
                "policy_recommendation": f"Priority intervention bottleneck affecting {def_pct}% of surveyed Nagpur villages."
            })

        insights.sort(key=lambda x: x["mean_abs_shap"], reverse=True)

        res = {
            "district": "Nagpur",
            "sample_size": total,
            "base_expected_value": 57.67,
            "global_importance_ranking": insights
        }
        self._cached_global_insights = res
        return res


shap_service = ShapExplainabilityService()
