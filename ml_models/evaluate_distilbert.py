"""
Nagpur Rural Multilingual Complaint Classification Evaluation Script
Evaluates fine-tuned DistilBERT model against test split and edge-case samples.
Computes Accuracy, Macro Precision, Macro Recall, Macro F1, Per-Class F1,
Confusion Matrix, and Low-Confidence (<0.50) detection efficacy.
"""

import os
import sys
import json
import numpy as np
import pandas as pd
from typing import Dict, Any

from sklearn.metrics import (
    accuracy_score,
    precision_recall_fscore_support,
    confusion_matrix,
    classification_report
)

# Add parent directory to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from ml_models.classify_complaint import ComplaintClassifier, CATEGORIES

def evaluate_pipeline():
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    model_dir = os.path.join(base_dir, "ml_models", "saved_models", "distilbert_complaints")
    data_path = os.path.join(base_dir, "datasets", "processed", "complaints_multilingual.csv")
    metrics_file = os.path.join(model_dir, "metrics.json")

    print("=================================================================")
    print("DISTILBERT MULTILINGUAL COMPLAINT MODEL EVALUATION REPORT")
    print("=================================================================")
    
    if os.path.exists(metrics_file):
        with open(metrics_file, "r", encoding="utf-8") as f:
            saved_metrics = json.load(f)
            print(f"Model Checkpoint:        {saved_metrics.get('model')}")
            print(f"Training Samples:        {saved_metrics.get('training_samples')}")
            print(f"Validation Samples:      {saved_metrics.get('validation_samples')}")
            print(f"Test Samples:            {saved_metrics.get('test_samples')}")
            print(f"Test Accuracy:           {saved_metrics['test_metrics']['accuracy'] * 100:.2f}%")
            print(f"Test Macro Precision:    {saved_metrics['test_metrics']['macro_precision']:.4f}")
            print(f"Test Macro Recall:       {saved_metrics['test_metrics']['macro_recall']:.4f}")
            print(f"Test Macro F1-Score:     {saved_metrics['test_metrics']['macro_f1']:.4f}")
            print(f"Training Duration:       {saved_metrics.get('training_duration_seconds')} seconds")

            print("\n---------------- Per-Class Performance ----------------")
            per_class_df = pd.DataFrame(saved_metrics.get("per_class_metrics", {})).T
            print(per_class_df)

            print("\n----------------- Confusion Matrix -----------------")
            cm = np.array(saved_metrics.get("confusion_matrix", []))
            if cm.size > 0:
                print(pd.DataFrame(cm, index=CATEGORIES, columns=CATEGORIES))

    # Evaluate live inference across samples
    print("\n---------------- Live Inference Benchmark ----------------")
    classifier = ComplaintClassifier(model_dir)
    df = pd.read_csv(data_path)

    # 1. Standard samples per language
    print("\nEvaluating Multi-lingual Representative Samples:")
    sample_queries = [
        # English
        ("The primary school roof is leaking and children cannot sit inside during rain.", "Education", "en"),
        ("Overhead drinking water tank has not been cleaned for 6 months and water is contaminated.", "Water", "en"),
        ("11KV high tension power cable snapped and fallen on the village square.", "Electricity", "en"),
        # Marathi
        ("गावाला जोडणारा मुख्य डांबरी रस्ता पूर्ण उखडला असून जागोजागी मोठे खड्डे पडले आहेत.", "Roads", "mr"),
        ("प्राथमिक आरोग्य केंद्रात रात्रीच्या वेळी डॉक्टर हजर नसतात, आणीबाणीत रुग्ण दगावतात.", "Healthcare", "mr"),
        ("गावातील उघडी गटारे तुंबली असून सांडपाणी थेट लोकांच्या घरांसमोर आणि अंगणात शिरत आहे.", "Sanitation", "mr"),
        # Hindi
        ("गांव का ट्रांसफार्मर फुक गया है और पूरा गांव पिछले तीन दिनों से घने अंधेरे में डूबा है।", "Electricity", "hi"),
        ("अस्पताल में बुखार और दर्द की जरूरी दवाइयां खत्म हैं, बाहर से खरीदनी पड़ रही हैं।", "Healthcare", "hi"),
        ("नल से बदबूदार और पीला गंदा पानी आ रहा है जिससे गांव में बच्चे बीमार हो रहे हैं।", "Water", "hi")
    ]

    correct_count = 0
    for query, expected_cat, lang in sample_queries:
        res = classifier.classify(query)
        match = "✓ MATCH" if res["predicted_category"] == expected_cat else "✗ MISMATCH"
        if match == "✓ MATCH":
            correct_count += 1
        print(f"[{lang.upper()}] Expected: {expected_cat:<12} | Predicted: {res['predicted_category']:<12} | Conf: {res['confidence']:.2%} | Sev: {res['severity']:<6} | {match}")

    print(f"\nSample Benchmark Accuracy: {correct_count}/{len(sample_queries)} ({correct_count/len(sample_queries)*100:.1f}%)")

    # 2. Edge case evaluation for low-confidence / manual review threshold
    print("\n---------------- Ambiguous / Low-Confidence Detection ----------------")
    edge_cases = df[df.get("is_edge_case", False) == True]
    if len(edge_cases) > 0:
        flagged_count = 0
        for _, row in edge_cases.iterrows():
            res = classifier.classify(row["text"], confidence_threshold=0.50)
            is_flagged = res["requires_manual_review"]
            if is_flagged:
                flagged_count += 1
            flag_str = "✓ FLAGGED FOR REVIEW" if is_flagged else "AUTOMATICALLY ACCEPTED"
            print(f"Text: '{row['text'][:40]}...' -> Pred: {res['predicted_category']} (Conf: {res['confidence']:.2%}) -> {flag_str}")
        print(f"\nAmbiguous Edge Cases Flagged: {flagged_count}/{len(edge_cases)} ({flagged_count/len(edge_cases)*100:.1f}%)")

    print("\nEvaluation successfully completed.")

if __name__ == "__main__":
    evaluate_pipeline()
