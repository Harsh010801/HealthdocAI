#!/usr/bin/env python3
"""
train_classifier.py — Simplified training script for health program classification
Trains a DistilBERT model on the JSONL training dataset
Usage: python train_classifier.py [--epochs 5] [--batch-size 8]
"""

import argparse
import json
import random
from pathlib import Path
import sys

import torch
from torch.utils.data import Dataset, DataLoader
from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification,
    get_linear_schedule_with_warmup,
)
from torch.optim import AdamW
from sklearn.metrics import classification_report, accuracy_score, f1_score
import numpy as np

# Paths
BACKEND_DIR = Path(__file__).parent
DATA_DIR = BACKEND_DIR / "data"
MODEL_DIR = BACKEND_DIR / "models"
TRAINING_DATA_FILE = DATA_DIR / "training_dataset.jsonl"

# Configuration
BASE_MODEL = "distilbert-base-uncased"
MAX_SEQ_LEN = 512
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

# Labels (5 categories including Mixed)
LABELS = [
    "TB_Control",
    "Immunization",
    "Mental_Health",
    "Vector_Borne_Disease",
    "Mixed"
]
LABEL_TO_ID = {label: i for i, label in enumerate(LABELS)}
ID_TO_LABEL = {i: label for label, i in LABEL_TO_ID.items()}

# Ensure directories exist
MODEL_DIR.mkdir(parents=True, exist_ok=True)


class HealthDataset(Dataset):
    """PyTorch dataset for health program classification."""

    def __init__(self, records, tokenizer, max_len=MAX_SEQ_LEN):
        self.records = records
        self.tokenizer = tokenizer
        self.max_len = max_len

    def __len__(self):
        return len(self.records)

    def __getitem__(self, idx):
        record = self.records[idx]
        text = record["text"]
        label = record["label"]

        # Tokenize
        encoding = self.tokenizer(
            text,
            max_length=self.max_len,
            padding="max_length",
            truncation=True,
            return_tensors="pt",
        )

        return {
            "input_ids": encoding["input_ids"].squeeze(0),
            "attention_mask": encoding["attention_mask"].squeeze(0),
            "labels": torch.tensor(LABEL_TO_ID[label], dtype=torch.long),
        }


def load_dataset(filepath):
    """Load JSONL training dataset."""
    records = []
    with open(filepath, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def train_epoch(model, loader, optimizer, scheduler, device):
    """Train one epoch."""
    model.train()
    total_loss = 0
    total_correct = 0
    total_count = 0

    for batch_idx, batch in enumerate(loader):
        input_ids = batch["input_ids"].to(device)
        attention_mask = batch["attention_mask"].to(device)
        labels = batch["labels"].to(device)

        optimizer.zero_grad()
        outputs = model(
            input_ids=input_ids,
            attention_mask=attention_mask,
            labels=labels,
        )

        loss = outputs.loss
        logits = outputs.logits

        loss.backward()
        optimizer.step()
        scheduler.step()

        total_loss += loss.item()
        preds = torch.argmax(logits, dim=1)
        total_correct += (preds == labels).sum().item()
        total_count += labels.size(0)

        if (batch_idx + 1) % 10 == 0:
            print(f"  Batch {batch_idx + 1}/{len(loader)}: Loss={loss.item():.4f}")

    avg_loss = total_loss / len(loader)
    avg_acc = total_correct / total_count
    return avg_loss, avg_acc


def evaluate(model, loader, device):
    """Evaluate on validation set."""
    model.eval()
    total_correct = 0
    total_count = 0
    all_preds = []
    all_labels = []

    with torch.no_grad():
        for batch in loader:
            input_ids = batch["input_ids"].to(device)
            attention_mask = batch["attention_mask"].to(device)
            labels = batch["labels"].to(device)

            outputs = model(
                input_ids=input_ids,
                attention_mask=attention_mask,
            )

            logits = outputs.logits
            preds = torch.argmax(logits, dim=1)

            total_correct += (preds == labels).sum().item()
            total_count += labels.size(0)

            all_preds.extend(preds.cpu().numpy())
            all_labels.extend(labels.cpu().numpy())

    avg_acc = total_correct / total_count

    # Compute F1 score
    f1 = f1_score(all_labels, all_preds, average='weighted', zero_division=0)

    return avg_acc, f1, all_preds, all_labels


def main(args):
    print(f"\n{'='*80}")
    print(f"TRAINING HEALTH PROGRAM CLASSIFIER")
    print(f"{'='*80}\n")

    # Check dataset exists
    if not TRAINING_DATA_FILE.exists():
        print(f"ERROR: Training dataset not found at {TRAINING_DATA_FILE}")
        print("Please run generate_training_data.py first")
        sys.exit(1)

    # Load dataset
    print(f"Loading training data from {TRAINING_DATA_FILE}...")
    all_records = load_dataset(TRAINING_DATA_FILE)
    print(f"Loaded {len(all_records)} training records")

    # Train/val split (80/20)
    random.seed(42)
    random.shuffle(all_records)
    split_idx = int(len(all_records) * 0.8)
    train_records = all_records[:split_idx]
    val_records = all_records[split_idx:]

    print(f"  Train: {len(train_records)}")
    print(f"  Val:   {len(val_records)}")

    # Show label distribution
    train_labels = {}
    for record in train_records:
        label = record["label"]
        train_labels[label] = train_labels.get(label, 0) + 1

    print(f"\nTraining label distribution:")
    for label in LABELS:
        count = train_labels.get(label, 0)
        pct = (count / len(train_records)) * 100 if train_records else 0
        print(f"  - {label:25s}: {count:5d} ({pct:5.1f}%)")

    # Load model and tokenizer
    print(f"\nLoading model: {BASE_MODEL}")
    tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL)
    model = AutoModelForSequenceClassification.from_pretrained(
        BASE_MODEL,
        num_labels=len(LABELS)
    ).to(DEVICE)

    print(f"Device: {DEVICE}")

    # Create dataloaders
    train_dataset = HealthDataset(train_records, tokenizer)
    val_dataset = HealthDataset(val_records, tokenizer)

    train_loader = DataLoader(
        train_dataset,
        batch_size=args.batch_size,
        shuffle=True,
    )
    val_loader = DataLoader(
        val_dataset,
        batch_size=args.batch_size,
        shuffle=False,
    )

    # Optimizer and scheduler
    optimizer = AdamW(model.parameters(), lr=2e-5)
    total_steps = len(train_loader) * args.epochs
    scheduler = get_linear_schedule_with_warmup(
        optimizer,
        num_warmup_steps=0,
        num_training_steps=total_steps,
    )

    # Training loop
    best_f1 = 0
    print(f"\nTraining for {args.epochs} epochs...\n")

    for epoch in range(args.epochs):
        print(f"--- Epoch {epoch + 1}/{args.epochs} ---")

        # Train
        train_loss, train_acc = train_epoch(model, train_loader, optimizer, scheduler, DEVICE)
        print(f"  Train Loss: {train_loss:.4f} | Train Acc: {train_acc:.4f}")

        # Validate
        val_acc, val_f1, preds, labels = evaluate(model, val_loader, DEVICE)
        print(f"  Val Acc: {val_acc:.4f} | Val F1: {val_f1:.4f}")

        # Save best model
        if val_f1 > best_f1:
            best_f1 = val_f1
            model_path = MODEL_DIR / f"model_best.pt"
            torch.save(model.state_dict(), model_path)
            print(f"  [SAVED] Best model: {model_path}")

        print()

    # Load best model and evaluate
    print(f"Loading best model and evaluating...")
    best_model_path = MODEL_DIR / "model_best.pt"
    model.load_state_dict(torch.load(best_model_path))
    val_acc, val_f1, preds, labels = evaluate(model, val_loader, DEVICE)

    # Classification report
    print(f"\n{'='*80}")
    print(f"FINAL VALIDATION RESULTS")
    print(f"{'='*80}\n")
    print(f"Accuracy: {val_acc:.4f}")
    print(f"F1 Score: {val_f1:.4f}\n")

    print("Classification Report:")
    # Get unique labels actually present in validation set
    unique_labels = sorted(set(labels))
    label_names = [LABELS[i] for i in unique_labels]
    report = classification_report(
        labels,
        preds,
        labels=unique_labels,
        target_names=label_names,
        zero_division=0,
    )
    print(report)

    # Save final model
    final_model_path = MODEL_DIR / "model_final.pt"
    torch.save(model.state_dict(), final_model_path)
    print(f"[SAVED] Final model: {final_model_path}")

    # Save metadata
    metadata = {
        "model": BASE_MODEL,
        "labels": LABELS,
        "max_seq_len": MAX_SEQ_LEN,
        "accuracy": float(val_acc),
        "f1_score": float(val_f1),
        "epochs": args.epochs,
        "batch_size": args.batch_size,
        "training_records": len(train_records),
        "validation_records": len(val_records),
    }
    metadata_path = MODEL_DIR / "metadata.json"
    metadata_path.write_text(json.dumps(metadata, indent=2))
    print(f"[SAVED] Metadata: {metadata_path}")

    print(f"\n{'='*80}\n")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Train health program classifier")
    parser.add_argument('--epochs', type=int, default=5, help="Number of epochs")
    parser.add_argument('--batch-size', type=int, default=8, help="Batch size")
    args = parser.parse_args()

    main(args)
