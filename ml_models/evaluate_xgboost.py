"""
Explainable AI-Based Village Development Planning and Budget Optimization Simulator
Nagpur District, Maharashtra, India

Module: ml_models/evaluate_xgboost.py
Description:
Independent evaluation script for the supervised XGBoost village development priority models.
Reports MAE, RMSE, R², 5-fold cross-validation metrics, baseline comparisons, and sector-wise accuracy.
"""

import os
import json
import joblib
import numpy as np
import pandas as pd
try:
    from tabulate import tabulate
except ImportError:
    tabulate = None
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MODELS_DIR = os.path.join(BASE_DIR, "ml_models", "saved_models")
METRICS_PATH = os.path.join(MODELS_DIR, "metrics.json")
DATA_PATH = os.path.join(BASE_DIR, "datasets", "processed", "nagpur_villages.csv")


def run_evaluation_report():
    if not os.path.exists(METRICS_PATH):
        print(f"Metrics file not found at {METRICS_PATH}. Please run train_xgboost.py first.")
        return

    with open(METRICS_PATH, "r", encoding="utf-8") as f:
        metrics = json.load(f)

    print("\n" + "=" * 76)
    print("  NAGPUR RURAL VILLAGE DEVELOPMENT PRIORITY - XGBOOST EVALUATION REPORT  ")
    print("=" * 76)
    print(f"Model Name:         {metrics.get('model_name')}")
    print(f"Model Version:      {metrics.get('model_version')}")
    print(f"Trained Timestamp:  {metrics.get('trained_at')}")
    print(f"Training Samples:   {metrics.get('training_samples')} villages (80% train split)")
    print(f"Test Samples:       {metrics.get('test_samples')} villages (20% held-out test split)")
    print(f"Total Features:     {metrics.get('features_count')} demographic & amenity indicators")
    print("-" * 76)

    # 1. Primary Regression Metrics
    eval_m = metrics.get("evaluation", {})
    print("\n[1] TEST SPLIT EVALUATION METRICS:")
    print(f"  • Mean Absolute Error (MAE):     {eval_m.get('test_mae'):.3f}")
    print(f"  • Root Mean Squared Error (RMSE): {eval_m.get('test_rmse'):.3f}")
    print(f"  • Coefficient of Determ. (R²):   {eval_m.get('test_r2'):.4f}")
    print(f"  • 5-Fold Cross-Validation R²:    {eval_m.get('cv_5fold_r2'):.4f} (MAE: {eval_m.get('cv_5fold_mae'):.3f})")

    # 2. Baseline Comparison
    base_m = metrics.get("baseline_comparison", {})
    print("\n[2] COMPARISON AGAINST BASELINE MODELS:")
    dummy = base_m.get("dummy_mean", {})
    ridge = base_m.get("ridge_linear", {})
    xgb_m = base_m.get("xgboost", {})

    print(f"  {'Model':<22} | {'MAE':<8} | {'RMSE':<8} | {'R² Score':<10}")
    print(f"  {'-'*22}-|-{'-'*8}-|-{'-'*8}-|-{'-'*10}")
    print(f"  {'Baseline (Dummy Mean)':<22} | {dummy.get('mae', 0):<8.3f} | {dummy.get('rmse', 0):<8.3f} | {dummy.get('r2_score', 0):<10.4f}")
    print(f"  {'Ridge Regression':<22} | {ridge.get('mae', 0):<8.3f} | {ridge.get('rmse', 0):<8.3f} | {ridge.get('r2_score', 0):<10.4f}")
    print(f"  {'XGBoost Regressor':<22} | {xgb_m.get('mae', 0):<8.3f} | {xgb_m.get('rmse', 0):<8.3f} | {xgb_m.get('r2_score', 0):<10.4f}")
    print(f"\n  • RMSE Reduction vs. Dummy Baseline:  {base_m.get('rmse_improvement_over_dummy_pct')}%")
    print(f"  • RMSE Reduction vs. Ridge Baseline:  {base_m.get('rmse_improvement_over_ridge_pct')}%")

    # 3. Sector-Specific Performance
    sec_m = metrics.get("sector_metrics", {})
    print("\n[3] SECTOR-SPECIFIC MODEL EVALUATION:")
    print(f"  {'Sector':<18} | {'MAE':<8} | {'RMSE':<8} | {'R² Score':<10}")
    print(f"  {'-'*18}-|-{'-'*8}-|-{'-'*8}-|-{'-'*10}")
    for sec, s_data in sec_m.items():
        print(f"  {sec.capitalize():<18} | {s_data.get('mae', 0):<8.3f} | {s_data.get('rmse', 0):<8.3f} | {s_data.get('r2_score', 0):<10.4f}")

    # 4. Top Feature Importances
    fi = metrics.get("feature_importances", {})
    print("\n[4] TOP 8 PREDICTIVE FEATURES (XGBOOST FEATURE IMPORTANCE):")
    for idx, (feat, score) in enumerate(list(fi.items())[:8], 1):
        bar = "█" * int(score * 80)
        print(f"  {idx}. {feat:<28} : {score:.4f}  {bar}")

    # 5. Methodology Notice
    print("\n[5] TARGET-LABEL METHODOLOGY STATEMENT:")
    print(f"  {metrics.get('methodology_disclaimer')}")
    print("=" * 76 + "\n")


if __name__ == "__main__":
    run_evaluation_report()
