"""
Explainable AI-Based Village Development Planning and Budget Optimization Simulator
Nagpur District, Maharashtra, India

Module: ml_models/predict_priority.py
Description:
Inference engine loading authentic trained XGBoost priority models.
Provides sector-wise (Water, Roads, Education, Healthcare, Sanitation, Electricity)
and overall development priority scores (0-100) and priority category rankings.
"""

import os
import json
import joblib
import numpy as np
import pandas as pd
from datetime import datetime, timezone
from typing import Dict, Any, Union, List, Optional

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MODELS_DIR = os.path.join(BASE_DIR, "ml_models", "saved_models")

SECTORS = ["water", "roads", "education", "healthcare", "sanitation", "electricity"]


class PriorityPredictor:
    def __init__(self, models_dir: str = MODELS_DIR):
        self.models_dir = models_dir
        self.model_overall = None
        self.sector_models = {}
        self.scaler = None
        self.feature_names = []
        self.metrics = {}
        self._load_artifacts()

    def _load_artifacts(self):
        """Loads serialized XGBoost models, preprocessor, and feature names."""
        overall_path = os.path.join(self.models_dir, "xgboost_overall.joblib")
        sectors_path = os.path.join(self.models_dir, "xgboost_sectors.joblib")
        scaler_path = os.path.join(self.models_dir, "preprocessor.joblib")
        features_path = os.path.join(self.models_dir, "feature_names.json")
        metrics_path = os.path.join(self.models_dir, "metrics.json")

        if not (os.path.exists(overall_path) and os.path.exists(scaler_path)):
            raise FileNotFoundError(
                f"Model artifacts not found in {self.models_dir}. Please run train_xgboost.py first."
            )

        self.model_overall = joblib.load(overall_path)
        if os.path.exists(sectors_path):
            self.sector_models = joblib.load(sectors_path)
        self.scaler = joblib.load(scaler_path)

        if os.path.exists(features_path):
            with open(features_path, "r", encoding="utf-8") as f:
                self.feature_names = json.load(f)

        if os.path.exists(metrics_path):
            with open(metrics_path, "r", encoding="utf-8") as f:
                self.metrics = json.load(f)

    @staticmethod
    def get_priority_category(score: float) -> str:
        """Standardized categorization based on development deprivation score."""
        if score >= 60.0:
            return "Critical"
        elif score >= 50.0:
            return "High"
        elif score >= 35.0:
            return "Medium"
        return "Low"

    def predict(self, data: Union[Dict[str, Any], pd.DataFrame]) -> Dict[str, Any]:
        """
        Executes inference for a single village dictionary or pandas Series/DataFrame.
        Returns:
            - overall_priority_score (0-100)
            - priority_category (Critical, High, Medium, Low)
            - sector_priority_scores (dict of scores 0-100 per sector)
            - sector_categories (dict of categories per sector)
            - model_version
            - prediction_timestamp
        """
        if isinstance(data, dict):
            row = dict(data)
            # Ensure derived features exist
            pop = float(max(1.0, row.get("population_total", row.get("total_population", 1.0))))
            hh = float(max(1.0, row.get("households", 1.0)))
            sc = float(row.get("sc_population", 0.0))
            st = float(row.get("st_population", 0.0))
            child = float(row.get("child_population_0_6", 0.0))

            row["sc_st_ratio"] = min(1.0, (sc + st) / pop)
            row["child_ratio"] = min(1.0, child / pop)
            row["persons_per_household"] = min(15.0, pop / hh)

            # Map alias keys if present
            if "primary_school_count" in row and "primary_schools_count" not in row:
                row["primary_schools_count"] = row["primary_school_count"]
            if "pucca_road_access" in row and "pucca_road" not in row:
                row["pucca_road"] = 1 if row["pucca_road_access"] else 0
            if "bus_service_available" in row and "public_bus_service" not in row:
                row["public_bus_service"] = 1 if row["bus_service_available"] else 0

            # Construct ordered vector
            vector = []
            for col in self.feature_names:
                val = row.get(col, 0.0)
                if isinstance(val, bool):
                    val = 1.0 if val else 0.0
                vector.append(float(val))

            df_input = pd.DataFrame([vector], columns=self.feature_names)
        else:
            df_input = data[self.feature_names].copy()

        # Scale features
        X_scaled = self.scaler.transform(df_input)
        X_scaled_df = pd.DataFrame(X_scaled, columns=self.feature_names)

        # Predict overall
        overall_pred = float(self.model_overall.predict(X_scaled_df)[0])
        overall_pred = round(float(np.clip(overall_pred, 5.0, 95.0)), 2)

        # Predict sector scores
        sector_scores = {}
        sector_cats = {}
        for sector in SECTORS:
            if sector in self.sector_models:
                s_pred = float(self.sector_models[sector].predict(X_scaled_df)[0])
                s_pred = round(float(np.clip(s_pred, 5.0, 95.0)), 2)
            else:
                s_pred = overall_pred

            sector_scores[sector] = s_pred
            sector_cats[sector] = self.get_priority_category(s_pred)

        category = self.get_priority_category(overall_pred)
        timestamp = datetime.now(timezone.utc).isoformat()

        return {
            "predicted_priority_score": overall_pred,
            "priority_category": category,
            "sector_priority_scores": sector_scores,
            "sector_categories": sector_cats,
            "model_version": self.metrics.get("model_version", "1.1.0-xgboost-nagpur"),
            "prediction_timestamp": timestamp,
            "target_label_methodology": (
                "Provisional rule-based multi-criteria deficit target score formulated "
                "from official Census 2011 indicators."
            ),
        }


# Singleton instance
_predictor = None


def get_predictor() -> PriorityPredictor:
    global _predictor
    if _predictor is None:
        _predictor = PriorityPredictor()
    return _predictor


def predict_village_priorities(features: Dict[str, Any]) -> Dict[str, Any]:
    predictor = get_predictor()
    return predictor.predict(features)


if __name__ == "__main__":
    predictor = get_predictor()
    sample = {
        "population_total": 2400,
        "households": 480,
        "literacy_rate": 68.5,
        "sc_population": 450,
        "st_population": 320,
        "child_population_0_6": 310,
        "drinking_water": 1,
        "tap_water_treated": 0,
        "tap_water_untreated": 1,
        "covered_well": 0,
        "hand_pump": 1,
        "tube_well": 0,
        "primary_schools_count": 1,
        "middle_schools_count": 0,
        "secondary_schools_count": 0,
        "primary_health_centres": 0,
        "primary_health_sub_centres": 0,
        "community_health_centres": 0,
        "dispensaries": 0,
        "hospitals": 0,
        "electricity": 1,
        "electricity_domestic_hours": 14,
        "electricity_agricultural": 0,
        "sanitation": 1,
        "drainage_closed": 0,
        "drainage_open": 1,
        "road_connectivity": 1,
        "pucca_road": 0,
        "public_bus_service": 0,
    }
    result = predictor.predict(sample)
    print("Sample Inference Result:")
    print(json.dumps(result, indent=2))
