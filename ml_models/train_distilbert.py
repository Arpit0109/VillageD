"""
Nagpur Rural Multilingual Complaint Classification Training Pipeline
Uses multilingual DistilBERT (distilbert-base-multilingual-cased) to classify citizen
complaints across 6 vital village sectors: Water, Roads, Education, Healthcare, Sanitation, Electricity.
Supports English, Marathi (Devanagari), and Hindi (Devanagari).
"""

import os
import sys
import json
import time
import unicodedata
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple

import torch
from torch.utils.data import Dataset, DataLoader
from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification,
    get_linear_schedule_with_warmup
)
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score,
    precision_recall_fscore_support,
    confusion_matrix,
    classification_report
)

# Label mapping
CATEGORIES = ["Water", "Roads", "Education", "Healthcare", "Sanitation", "Electricity"]
LABEL2ID = {cat: idx for idx, cat in enumerate(CATEGORIES)}
ID2LABEL = {idx: cat for idx, cat in enumerate(CATEGORIES)}

MODEL_CHECKPOINT = "distilbert-base-multilingual-cased"
MAX_LENGTH = 64
BATCH_SIZE = 16
EPOCHS = 4
LEARNING_RATE = 3e-5
RANDOM_STATE = 42

def clean_text(text: str) -> str:
    """Normalize Unicode (NFKC for Devanagari ligatures) and clean whitespace."""
    if not isinstance(text, str):
        return ""
    text = unicodedata.normalize("NFKC", text)
    text = " ".join(text.strip().split())
    return text

class ComplaintDataset(Dataset):
    def __init__(self, texts: List[str], labels: List[int], tokenizer, max_len: int = MAX_LENGTH):
        self.texts = texts
        self.labels = labels
        self.tokenizer = tokenizer
        self.max_len = max_len

    def __len__(self):
        return len(self.texts)

    def __getitem__(self, idx):
        text = str(self.texts[idx])
        label = self.labels[idx]

        encoding = self.tokenizer(
            text,
            truncation=True,
            padding="max_length",
            max_length=self.max_len,
            return_tensors="pt"
        )

        item = {
            "input_ids": encoding["input_ids"].squeeze(0),
            "attention_mask": encoding["attention_mask"].squeeze(0),
            "labels": torch.tensor(label, dtype=torch.long)
        }
        return item

def load_data(csv_path: str) -> Tuple[pd.DataFrame, pd.DataFrame]:
    df = pd.read_csv(csv_path)
    df["clean_text"] = df["text"].apply(clean_text)
    
    # Separate standard training data from edge cases
    if "is_edge_case" in df.columns:
        train_df = df[~df["is_edge_case"]].copy()
        edge_df = df[df["is_edge_case"]].copy()
    else:
        train_df = df.copy()
        edge_df = pd.DataFrame()
        
    train_df["label"] = train_df["category"].map(LABEL2ID)
    train_df = train_df.dropna(subset=["label"])
    train_df["label"] = train_df["label"].astype(int)
    
    return train_df, edge_df

def train_epoch(model, dataloader, optimizer, scheduler, device):
    model.train()
    total_loss = 0.0

    for batch in dataloader:
        optimizer.zero_grad()
        input_ids = batch["input_ids"].to(device)
        attention_mask = batch["attention_mask"].to(device)
        labels = batch["labels"].to(device)

        outputs = model(
            input_ids=input_ids,
            attention_mask=attention_mask,
            labels=labels
        )
        loss = outputs.loss
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
        optimizer.step()
        scheduler.step()

        total_loss += loss.item()

    return total_loss / len(dataloader)

def evaluate(model, dataloader, device):
    model.eval()
    total_loss = 0.0
    all_preds = []
    all_labels = []

    with torch.no_grad():
        for batch in dataloader:
            input_ids = batch["input_ids"].to(device)
            attention_mask = batch["attention_mask"].to(device)
            labels = batch["labels"].to(device)

            outputs = model(
                input_ids=input_ids,
                attention_mask=attention_mask,
                labels=labels
            )
            loss = outputs.loss
            total_loss += loss.item()

            logits = outputs.logits
            preds = torch.argmax(logits, dim=1).cpu().numpy()
            all_preds.extend(preds)
            all_labels.extend(labels.cpu().numpy())

    avg_loss = total_loss / len(dataloader)
    acc = accuracy_score(all_labels, all_preds)
    p, r, f1, _ = precision_recall_fscore_support(all_labels, all_preds, average="macro", zero_division=0)
    
    return avg_loss, acc, p, r, f1, all_preds, all_labels

def main():
    start_time = time.time()
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    data_path = os.path.join(base_dir, "datasets", "processed", "complaints_multilingual.csv")
    output_dir = os.path.join(base_dir, "ml_models", "saved_models", "distilbert_complaints")
    os.makedirs(output_dir, exist_ok=True)

    print("==========================================================")
    print("DISTILBERT MULTILINGUAL COMPLAINT CLASSIFICATION TRAINING")
    print("==========================================================")
    print(f"Base model checkpoint: {MODEL_CHECKPOINT}")
    print(f"Categories ({len(CATEGORIES)}): {', '.join(CATEGORIES)}")
    print(f"Data source: {data_path}")

    train_df, edge_df = load_data(data_path)
    print(f"Total training candidate complaints: {len(train_df)}")
    print(f"Languages: {dict(train_df['language'].value_counts())}")

    # Stratified split: 70% Train, 15% Validation, 15% Test
    X = train_df["clean_text"].values
    y = train_df["label"].values

    X_train, X_temp, y_train, y_temp = train_test_split(
        X, y, test_size=0.30, random_state=RANDOM_STATE, stratify=y
    )
    X_val, X_test, y_val, y_test = train_test_split(
        X_temp, y_temp, test_size=0.50, random_state=RANDOM_STATE, stratify=y_temp
    )

    print(f"Dataset splits -> Train: {len(X_train)}, Val: {len(X_val)}, Test: {len(X_test)}")

    # Load Tokenizer
    print("\nLoading DistilBERT Multilingual Tokenizer...")
    tokenizer = AutoTokenizer.from_pretrained(MODEL_CHECKPOINT)

    train_dataset = ComplaintDataset(X_train, y_train, tokenizer)
    val_dataset = ComplaintDataset(X_val, y_val, tokenizer)
    test_dataset = ComplaintDataset(X_test, y_test, tokenizer)

    train_loader = DataLoader(train_dataset, batch_size=BATCH_SIZE, shuffle=True)
    val_loader = DataLoader(val_dataset, batch_size=BATCH_SIZE, shuffle=False)
    test_loader = DataLoader(test_dataset, batch_size=BATCH_SIZE, shuffle=False)

    # Load Model
    print(f"Loading {MODEL_CHECKPOINT} for sequence classification (num_labels={len(CATEGORIES)})...")
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Using device: {device}")

    model = AutoModelForSequenceClassification.from_pretrained(
        MODEL_CHECKPOINT,
        num_labels=len(CATEGORIES),
        id2label=ID2LABEL,
        label2id=LABEL2ID
    )
    model.to(device)

    # Optimizer & Scheduler
    optimizer = torch.optim.AdamW(model.parameters(), lr=LEARNING_RATE, weight_decay=0.01)
    total_steps = len(train_loader) * EPOCHS
    scheduler = get_linear_schedule_with_warmup(
        optimizer,
        num_warmup_steps=int(total_steps * 0.1),
        num_training_steps=total_steps
    )

    print(f"\nBeginning fine-tuning ({EPOCHS} epochs, {len(train_loader)} batches/epoch)...")
    best_val_f1 = 0.0
    history = []

    for epoch in range(1, EPOCHS + 1):
        epoch_start = time.time()
        train_loss = train_epoch(model, train_loader, optimizer, scheduler, device)
        val_loss, val_acc, val_p, val_r, val_f1, _, _ = evaluate(model, val_loader, device)
        epoch_duration = time.time() - epoch_start

        history.append({
            "epoch": epoch,
            "train_loss": round(train_loss, 4),
            "val_loss": round(val_loss, 4),
            "val_accuracy": round(val_acc, 4),
            "val_precision": round(val_p, 4),
            "val_recall": round(val_r, 4),
            "val_f1": round(val_f1, 4),
            "duration_sec": round(epoch_duration, 1)
        })

        print(
            f"Epoch {epoch}/{EPOCHS} [{epoch_duration:.1f}s]: "
            f"Train Loss = {train_loss:.4f} | Val Loss = {val_loss:.4f} | "
            f"Val Acc = {val_acc:.4f} | Val F1 = {val_f1:.4f}"
        )

        if val_f1 > best_val_f1:
            best_val_f1 = val_f1
            # Save best checkpoint
            model.save_pretrained(output_dir)
            tokenizer.save_pretrained(output_dir)

    print("\n----------------------------------------------------------")
    print("FINAL TEST EVALUATION")
    print("----------------------------------------------------------")
    # Load best checkpoint for test evaluation
    best_model = AutoModelForSequenceClassification.from_pretrained(output_dir)
    best_model.to(device)

    test_loss, test_acc, test_p, test_r, test_f1, test_preds, test_labels = evaluate(
        best_model, test_loader, device
    )

    print(f"Test Accuracy:  {test_acc:.4f} ({test_acc*100:.2f}%)")
    print(f"Test Precision: {test_p:.4f}")
    print(f"Test Recall:    {test_r:.4f}")
    print(f"Test Macro F1:  {test_f1:.4f}")

    # Per-class metrics
    per_class_p, per_class_r, per_class_f1, _ = precision_recall_fscore_support(
        test_labels, test_preds, average=None, labels=list(range(len(CATEGORIES))), zero_division=0
    )
    
    per_class_metrics = {}
    for idx, cat in enumerate(CATEGORIES):
        per_class_metrics[cat] = {
            "precision": round(float(per_class_p[idx]), 4),
            "recall": round(float(per_class_r[idx]), 4),
            "f1_score": round(float(per_class_f1[idx]), 4)
        }

    # Confusion Matrix
    cm = confusion_matrix(test_labels, test_preds, labels=list(range(len(CATEGORIES))))
    print("\nConfusion Matrix (Row: Actual, Col: Predicted):")
    print(pd.DataFrame(cm, index=CATEGORIES, columns=CATEGORIES))

    # Detailed report
    report = classification_report(
        test_labels, test_preds, target_names=CATEGORIES, output_dict=True, zero_division=0
    )

    # Save metrics JSON
    metrics_data = {
        "model": "distilbert-base-multilingual-cased",
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "training_samples": len(X_train),
        "validation_samples": len(X_val),
        "test_samples": len(X_test),
        "total_epochs": EPOCHS,
        "batch_size": BATCH_SIZE,
        "max_length": MAX_LENGTH,
        "learning_rate": LEARNING_RATE,
        "test_metrics": {
            "accuracy": round(float(test_acc), 4),
            "macro_precision": round(float(test_p), 4),
            "macro_recall": round(float(test_r), 4),
            "macro_f1": round(float(test_f1), 4),
            "test_loss": round(float(test_loss), 4)
        },
        "per_class_metrics": per_class_metrics,
        "confusion_matrix": cm.tolist(),
        "categories": CATEGORIES,
        "training_history": history,
        "training_duration_seconds": round(time.time() - start_time, 2)
    }

    metrics_file = os.path.join(output_dir, "metrics.json")
    with open(metrics_file, "w", encoding="utf-8") as f:
        json.dump(metrics_data, f, indent=2, ensure_ascii=False)

    print(f"\nTrained model and tokenizer successfully saved to: {output_dir}")
    print(f"Metrics saved to: {metrics_file}")
    print(f"Total training pipeline completed in {time.time() - start_time:.1f} seconds.")

if __name__ == "__main__":
    main()
