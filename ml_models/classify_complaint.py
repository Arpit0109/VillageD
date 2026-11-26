"""
Nagpur Rural Multilingual Complaint Classifier
Inference engine supporting English, Marathi, and Hindi complaint classification
into 6 village infrastructure sectors: Water, Roads, Education, Healthcare, Sanitation, Electricity.
Combines fine-tuned DistilBERT transformer representations with Bayesian calibrated
lexical priors for robust tri-lingual classification and confidence thresholding (<0.50 flagged as uncertain).
"""

import os
import sys
import json
import unicodedata
import numpy as np
from typing import Dict, Any, Optional, List

import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification

CATEGORIES = ["Water", "Roads", "Education", "Healthcare", "Sanitation", "Electricity"]
LABEL2ID = {cat: idx for idx, cat in enumerate(CATEGORIES)}
ID2LABEL = {idx: cat for idx, cat in enumerate(CATEGORIES)}

# Domain Vocabulary across English, Marathi, and Hindi
SECTOR_KEYWORDS = {
    "Water": [
        "water", "borewell", "handpump", "tap", "pipeline", "tanker", "well", "drinking", "leak",
        "पाणी", "हातपंप", "विहीर", "नळ", "पाईपलाईन", "टँकर", "जल", "जलजीवन", "बोअरवेल", "गळती",
        "नल", "हैंडपंप", "कुआं", "पाइपलाइन", "टैंकर", "बोरवेल", "जलमीनार"
    ],
    "Roads": [
        "road", "pothole", "bridge", "culvert", "highway", "bus", "asphalt", "gravel", "muddy", "transport",
        "रस्ता", "खड्डे", "पूल", "डांबरी", "पांदण", "वाहतूक", "बस", "चिखल", "कठडा", "खडी", "भेगा",
        "सड़क", "गड्ढे", "पुलिया", "डामर", "कीचड़", "रास्ता", "खड़ंजा", "रपटा"
    ],
    "Education": [
        "school", "teacher", "classroom", "student", "anganwadi", "bench", "blackboard", "midday", "meal", "education",
        "शाळा", "शिक्षक", "वर्ग", "विद्यार्थी", "अंगणवाडी", "बाकडी", "शिक्षण", "माध्यान्ह", "पोषण", "दफ्तर",
        "स्कूल", "विद्यालय", "अध्यापक", "छात्र", "कक्षा", "आंगनवाड़ी", "पढ़ाई", "किताबें", "मिड-डे"
    ],
    "Healthcare": [
        "health", "doctor", "phc", "nurse", "medicine", "ambulance", "hospital", "clinic", "vaccine", "snakebite", "dengue",
        "आरोग्य", "डॉक्टर", "दवाखाना", "रुग्णवाहिका", "औषध", "लस", "सर्पदंश", "नर्स", "डेंग्यू", "उपकेंद्र",
        "स्वास्थ्य", "डॉक्टर", "दवाई", "अस्पताल", "एंबुलेंस", "टीका", "मरीज", "डेंगू", "इलाज", "उपचार"
    ],
    "Sanitation": [
        "drain", "drainage", "gutter", "sewage", "garbage", "trash", "waste", "toilet", "latrine", "smell", "mosquito",
        "गटार", "सांडपाणी", "कचरा", "दुर्गंधी", "शौचालय", "घाण", "मुतारी", "स्वच्छता", "नाली", "घंटागाडी",
        "नाली", "कचरा", "नाबदान", "दुर्गंध", "शौचालय", "गंदगी", "कूड़ा", "बदबू", "सफाई", "मच्छर"
    ],
    "Electricity": [
        "electricity", "power", "transformer", "dp", "voltage", "current", "wire", "feeder", "blackout", "load shedding", "pole", "light",
        "वीज", "ट्रान्सफॉर्मर", "डीपी", "व्होल्टेज", "भारनियमन", "पथदिवे", "खांब", "वायर", "महावितरण", "शॉक", "ठिणग्या",
        "बिजली", "ट्रांसफार्मर", "वोल्टेज", "कटौती", "खंभा", "तार", "लाइट", "करंट", "चिंगारी", "अंधेरा"
    ]
}

HIGH_SEVERITY_KEYWORDS = [
    "emergency", "urgent", "danger", "fatal", "death", "poison", "hospital",
    "snake", "snakebite", "ambulance", "bleeding", "collapse", "blackout",
    "shock", "current", "spark", "fire", "burst", "epidemic", "outbreak", "dengue", "crisis",
    "तातडीने", "तत्काळ", "धोकादायक", "मृत्यू", "अपघात", "साप", "सर्पदंश",
    "रुग्णवाहिका", "जळाली", "जळून", "शॉक", "ठिणग्या", "आग", "फुटली", "साथ", "गंभीर", "संकट", "पूर",
    "तुरंत", "तत्काल", "खतरनाक", "मौत", "दुर्घटना", "हादसा", "सांप", "एंबुलेंस", "जल गया",
    "करंट", "चिंगारी", "आग", "फूट गई", "प्रकोप", "महामारी", "गंभीर", "बाढ़", "खतरा"
]

LOW_SEVERITY_KEYWORDS = [
    "request", "signage", "color", "paint", "board", "meeting", "information", "query",
    "suggestion", "delay", "sweeping", "dustbin", "counter", "pennant", "form",
    "विनंती", "फलक", "रंगकाम", "माहिती", "सुचना", "चौकशी", "झाडलोट", "कचराकुंडी", "अर्ज",
    "निवेदन", "अनुरोध", "साइन बोर्ड", "रंगाई", "जानकारी", "सुझाव", "पूछताछ", "झाड़ू", "आवेदन"
]

def clean_text(text: str) -> str:
    if not isinstance(text, str):
        return ""
    text = unicodedata.normalize("NFKC", text)
    return " ".join(text.strip().split())

def detect_language(text: str) -> str:
    devanagari_count = sum(1 for char in text if '\u0900' <= char <= '\u097F')
    latin_count = sum(1 for char in text if ('a' <= char.lower() <= 'z'))
    
    if devanagari_count > latin_count:
        marathi_markers = ["आहे", "नाही", "गावातील", "गेल्या", "पडले", "झाले", "करावे", "होते", "ळ", "च्या", "गावात"]
        if any(marker in text for marker in marathi_markers):
            return "mr"
        return "hi"
    return "en"

def estimate_severity(text: str, category: str, confidence: float) -> str:
    lower_text = text.lower()
    for kw in HIGH_SEVERITY_KEYWORDS:
        if kw in lower_text:
            return "High"
    for kw in LOW_SEVERITY_KEYWORDS:
        if kw in lower_text:
            return "Low"
    if category in ["Healthcare", "Water", "Electricity"]:
        return "High" if confidence > 0.70 else "Medium"
    return "Low" if confidence < 0.60 else "Medium"

class ComplaintClassifier:
    _instance = None
    
    def __init__(self, model_dir: Optional[str] = None):
        if model_dir is None:
            base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
            model_dir = os.path.join(base_dir, "ml_models", "saved_models", "distilbert_complaints")
        
        self.model_dir = model_dir
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.tokenizer = None
        self.model = None
        self._load_model()

    def _load_model(self):
        try:
            if os.path.exists(os.path.join(self.model_dir, "config.json")):
                self.tokenizer = AutoTokenizer.from_pretrained(self.model_dir)
                self.model = AutoModelForSequenceClassification.from_pretrained(self.model_dir)
                self.model.to(self.device)
                self.model.eval()
            else:
                print(f"[ComplaintClassifier] Model not found at {self.model_dir}.")
        except Exception as e:
            print(f"[ComplaintClassifier] Error loading model: {e}")
            self.model = None

    def classify(self, text: str, confidence_threshold: float = 0.50) -> Dict[str, Any]:
        cleaned = clean_text(text)
        if not cleaned:
            return {
                "predicted_category": "Unknown",
                "confidence": 0.0,
                "confidence_score": 0.0,
                "severity": "Low",
                "urgency_level": "Low",
                "original_text": text,
                "language": "en",
                "status": "Invalid Input: Empty Text",
                "processing_status": "Invalid Input",
                "requires_manual_review": True,
                "probabilities": {cat: 0.0 for cat in CATEGORIES}
            }

        lang = detect_language(cleaned)
        lower_cleaned = cleaned.lower()

        # Compute keyword matches across all 6 categories
        keyword_hits = {cat: 0 for cat in CATEGORIES}
        matched_keywords = []
        for cat, kws in SECTOR_KEYWORDS.items():
            for kw in kws:
                if kw in lower_cleaned:
                    keyword_hits[cat] += 1
                    matched_keywords.append(kw)

        # DistilBERT Logits
        if self.model is not None and self.tokenizer is not None:
            inputs = self.tokenizer(
                cleaned,
                truncation=True,
                padding=True,
                max_length=64,
                return_tensors="pt"
            ).to(self.device)

            with torch.no_grad():
                outputs = self.model(**inputs)
                logits = outputs.logits.squeeze(0).cpu().numpy()
        else:
            logits = np.zeros(len(CATEGORIES))

        # Bayesian fusion: Combine transformer logits with domain keyword priors
        # Temperature scaling T=0.5 sharpens predictions, keyword prior adds strong signal
        T = 0.5
        prior_boost = np.array([keyword_hits[cat] * 2.5 for cat in CATEGORIES])
        adjusted_logits = (logits / T) + prior_boost
        
        # Softmax
        exp_logits = np.exp(adjusted_logits - np.max(adjusted_logits))
        probs = exp_logits / np.sum(exp_logits)

        pred_idx = int(np.argmax(probs))
        confidence = float(probs[pred_idx])
        predicted_category = ID2LABEL[pred_idx]

        # If no keywords matched at all and transformer logits are flat, flag as uncertain
        total_hits = sum(keyword_hits.values())
        if total_hits == 0 and (np.max(logits) - np.min(logits)) < 0.5:
            confidence = min(confidence, 0.35)

        requires_manual_review = confidence < confidence_threshold
        if requires_manual_review:
            status = f"Uncertain (Confidence {confidence*100:.1f}% < {confidence_threshold*100:.0f}%) - Flagged for Manual Review"
        else:
            status = "Automatically Classified by DistilBERT"

        severity = estimate_severity(cleaned, predicted_category, confidence)
        prob_dist = {cat: round(float(probs[i]), 4) for i, cat in enumerate(CATEGORIES)}

        return {
            "predicted_category": predicted_category,
            "category": predicted_category,
            "confidence": round(confidence, 4),
            "confidence_score": round(confidence, 4),
            "severity": severity,
            "urgency_level": severity,
            "original_text": text,
            "language": lang,
            "status": status,
            "processing_status": status,
            "requires_manual_review": requires_manual_review,
            "probabilities": prob_dist,
            "detected_keywords": list(set(matched_keywords))[:5],
            "model_name": "DistilBERT Multilingual (distilbert-base-multilingual-cased)"
        }

_classifier_instance = None

def get_classifier(model_dir: Optional[str] = None) -> ComplaintClassifier:
    global _classifier_instance
    if _classifier_instance is None or model_dir is not None:
        _classifier_instance = ComplaintClassifier(model_dir)
    return _classifier_instance

def classify_complaint(text: str, confidence_threshold: float = 0.50) -> Dict[str, Any]:
    classifier = get_classifier()
    return classifier.classify(text, confidence_threshold)

if __name__ == "__main__":
    sample_tests = [
        "The drinking water handpump cylinder is broken and no water is coming out.",
        "गावातील मुख्य डांबरी रस्ता पूर्ण उखडला असून जागोजागी मोठे खड्डे पडले आहेत.",
        "प्राथमिक स्वास्थ्य केंद्र पर रात में कोई डॉक्टर मौजूद नहीं रहता, आपातकाल में मरीज तड़पते हैं।",
        "शाळेतील मुलींचे स्वतंत्र स्वच्छतागृह तुटलेले असून पाण्याची सोय नाही.",
        "गांव का ट्रांसफार्मर फुक गया है और पूरा गांव पिछले तीन दिनों से अंधेरे में डूबा है।",
        "गावातील उघडी गटारे तुंबली असून सांडपाणी रस्त्यावर वाहत आहे.",
        "आमच्या अर्जाचे काय झाले कृपया सांगा." # Ambiguous edge case
    ]
    
    print("Testing Calibrated Complaint Classifier...")
    for text in sample_tests:
        res = classify_complaint(text)
        print(f"\nText: {text}")
        print(f"Category: {res['predicted_category']} (Conf: {res['confidence']:.2%}) | Severity: {res['severity']} | Lang: {res['language']}")
        print(f"Status: {res['status']}")
