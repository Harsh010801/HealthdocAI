#!/usr/bin/env python3
"""
evaluate_model.py - Comprehensive model evaluation and performance analysis
Generates detailed metrics, confusion matrix, and performance benchmarks
"""

import json
import time
import argparse
from pathlib import Path
from typing import Dict, List, Tuple
import sys

import torch
import numpy as np
from torch.utils.data import Dataset, DataLoader
from transformers import AutoTokenizer, AutoModelForSequenceClassification
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    accuracy_score,
    precision_recall_fscore_support,
    roc_auc_score,
    matthews_corrcoef
)
import psutil

# Paths
BACKEND_DIR = Path(__file__).parent
DATA_DIR = BACKEND_DIR / "data"
MODEL_DIR = BACKEND_DIR / "models"
TRAINING_DATA_FILE = DATA_DIR / "training_dataset.jsonl"
MODEL_PATH = MODEL_DIR / "model_best.pt"
METADATA_PATH = MODEL_DIR / "metadata.json"
REPORT_PATH = MODEL_DIR / "evaluation_report.json"

# Configuration
BASE_MODEL = "distilbert-base-uncased"
MAX_SEQ_LEN = 512
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

# Labels
LABELS = [
    "TB_Control",
    "Immunization",
    "Mental_Health",
    "Vector_Borne_Disease",
    "Mixed"
]
LABEL_TO_ID = {label: i for i, label in enumerate(LABELS)}
ID_TO_LABEL = {i: label for label, i in LABEL_TO_ID.items()}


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


def get_model_size(model_path: Path) -> Dict:
    """Get model file size in various units."""
    size_bytes = model_path.stat().st_size
    return {
        "bytes": size_bytes,
        "kilobytes": round(size_bytes / 1024, 2),
        "megabytes": round(size_bytes / (1024 * 1024), 2),
        "gigabytes": round(size_bytes / (1024 * 1024 * 1024), 4)
    }


def get_memory_usage() -> Dict:
    """Get current memory usage."""
    process = psutil.Process()
    mem_info = process.memory_info()
    return {
        "rss_mb": round(mem_info.rss / (1024 * 1024), 2),
        "vms_mb": round(mem_info.vms / (1024 * 1024), 2)
    }


def evaluate_model(model, loader, device) -> Tuple[Dict, List, List, List]:
    """
    Comprehensive model evaluation.
    Returns metrics, predictions, true labels, and inference times.
    """
    model.eval()
    all_preds = []
    all_labels = []
    all_probs = []
    inference_times = []

    print("\nRunning inference on validation set...")

    with torch.no_grad():
        for batch_idx, batch in enumerate(loader):
            input_ids = batch["input_ids"].to(device)
            attention_mask = batch["attention_mask"].to(device)
            labels = batch["labels"].to(device)

            # Measure inference time
            start_time = time.time()
            outputs = model(
                input_ids=input_ids,
                attention_mask=attention_mask,
            )
            inference_time = time.time() - start_time
            inference_times.append(inference_time)

            logits = outputs.logits
            probs = torch.softmax(logits, dim=1)
            preds = torch.argmax(logits, dim=1)

            all_preds.extend(preds.cpu().numpy())
            all_labels.extend(labels.cpu().numpy())
            all_probs.extend(probs.cpu().numpy())

            if (batch_idx + 1) % 10 == 0:
                print(f"  Processed {batch_idx + 1}/{len(loader)} batches...")

    all_preds = np.array(all_preds)
    all_labels = np.array(all_labels)
    all_probs = np.array(all_probs)

    # Calculate comprehensive metrics
    metrics = {}

    # Basic metrics
    metrics["accuracy"] = float(accuracy_score(all_labels, all_preds))

    # Per-class metrics
    precision, recall, f1, support = precision_recall_fscore_support(
        all_labels, all_preds, average=None, zero_division=0
    )

    # Weighted averages
    precision_weighted, recall_weighted, f1_weighted, _ = precision_recall_fscore_support(
        all_labels, all_preds, average='weighted', zero_division=0
    )

    metrics["precision_weighted"] = float(precision_weighted)
    metrics["recall_weighted"] = float(recall_weighted)
    metrics["f1_weighted"] = float(f1_weighted)

    # Macro averages
    precision_macro, recall_macro, f1_macro, _ = precision_recall_fscore_support(
        all_labels, all_preds, average='macro', zero_division=0
    )

    metrics["precision_macro"] = float(precision_macro)
    metrics["recall_macro"] = float(recall_macro)
    metrics["f1_macro"] = float(f1_macro)

    # Matthews Correlation Coefficient
    metrics["matthews_corrcoef"] = float(matthews_corrcoef(all_labels, all_preds))

    # Per-class detailed metrics
    metrics["per_class"] = {}
    unique_labels = sorted(set(all_labels))

    for idx, label_id in enumerate(unique_labels):
        label_name = LABELS[label_id]
        metrics["per_class"][label_name] = {
            "precision": float(precision[idx]) if idx < len(precision) else 0.0,
            "recall": float(recall[idx]) if idx < len(recall) else 0.0,
            "f1_score": float(f1[idx]) if idx < len(f1) else 0.0,
            "support": int(support[idx]) if idx < len(support) else 0
        }

    # Confusion matrix
    cm = confusion_matrix(all_labels, all_preds)
    metrics["confusion_matrix"] = cm.tolist()

    # Performance metrics
    metrics["performance"] = {
        "total_inference_time_seconds": float(sum(inference_times)),
        "avg_inference_time_seconds": float(np.mean(inference_times)),
        "min_inference_time_seconds": float(np.min(inference_times)),
        "max_inference_time_seconds": float(np.max(inference_times)),
        "std_inference_time_seconds": float(np.std(inference_times)),
        "samples_per_second": float(len(all_labels) / sum(inference_times)),
        "memory_usage": get_memory_usage()
    }

    return metrics, all_preds.tolist(), all_labels.tolist(), all_probs.tolist()


def print_evaluation_report(metrics: Dict, metadata: Dict):
    """Print formatted evaluation report to console."""
    print("\n" + "="*80)
    print("MODEL EVALUATION REPORT")
    print("="*80)

    print(f"\n{'MODEL INFORMATION':^80}")
    print("-"*80)
    print(f"Model Architecture: {metadata.get('model', 'N/A')}")
    print(f"Device: {DEVICE}")
    print(f"Max Sequence Length: {metadata.get('max_seq_len', 'N/A')}")
    print(f"Training Epochs: {metadata.get('epochs', 'N/A')}")
    print(f"Batch Size: {metadata.get('batch_size', 'N/A')}")
    print(f"Labels: {', '.join(metadata.get('labels', []))}")

    print(f"\n{'OVERALL PERFORMANCE METRICS':^80}")
    print("-"*80)
    print(f"Accuracy:                {metrics['accuracy']:.4f} ({metrics['accuracy']*100:.2f}%)")
    print(f"Precision (Weighted):    {metrics['precision_weighted']:.4f} ({metrics['precision_weighted']*100:.2f}%)")
    print(f"Recall (Weighted):       {metrics['recall_weighted']:.4f} ({metrics['recall_weighted']*100:.2f}%)")
    print(f"F1 Score (Weighted):     {metrics['f1_weighted']:.4f} ({metrics['f1_weighted']*100:.2f}%)")
    print(f"")
    print(f"Precision (Macro):       {metrics['precision_macro']:.4f} ({metrics['precision_macro']*100:.2f}%)")
    print(f"Recall (Macro):          {metrics['recall_macro']:.4f} ({metrics['recall_macro']*100:.2f}%)")
    print(f"F1 Score (Macro):        {metrics['f1_macro']:.4f} ({metrics['f1_macro']*100:.2f}%)")
    print(f"")
    print(f"Matthews Correlation:    {metrics['matthews_corrcoef']:.4f}")

    print(f"\n{'PER-CLASS PERFORMANCE':^80}")
    print("-"*80)
    print(f"{'Class':<30} {'Precision':>12} {'Recall':>12} {'F1-Score':>12} {'Support':>10}")
    print("-"*80)

    for class_name, class_metrics in metrics["per_class"].items():
        print(f"{class_name:<30} "
              f"{class_metrics['precision']:>11.4f} "
              f"{class_metrics['recall']:>11.4f} "
              f"{class_metrics['f1_score']:>11.4f} "
              f"{class_metrics['support']:>10}")

    print(f"\n{'CONFUSION MATRIX':^80}")
    print("-"*80)
    cm = np.array(metrics["confusion_matrix"])
    present_labels = [LABELS[i] for i in sorted(set(metrics.get("unique_labels", [])))]

    if present_labels:
        # Header
        print(f"{'True\\Pred':<25}", end="")
        for label in present_labels:
            print(f"{label[:10]:>12}", end="")
        print()
        print("-"*80)

        # Rows
        for i, true_label in enumerate(present_labels):
            print(f"{true_label:<25}", end="")
            for j in range(len(present_labels)):
                print(f"{cm[i][j]:>12}", end="")
            print()

    perf = metrics["performance"]
    print(f"\n{'INFERENCE PERFORMANCE':^80}")
    print("-"*80)
    print(f"Total Inference Time:    {perf['total_inference_time_seconds']:.4f} seconds")
    print(f"Average Time per Batch:  {perf['avg_inference_time_seconds']:.6f} seconds")
    print(f"Min Time per Batch:      {perf['min_inference_time_seconds']:.6f} seconds")
    print(f"Max Time per Batch:      {perf['max_inference_time_seconds']:.6f} seconds")
    print(f"Std Dev:                 {perf['std_inference_time_seconds']:.6f} seconds")
    print(f"Throughput:              {perf['samples_per_second']:.2f} samples/second")

    print(f"\n{'MEMORY USAGE':^80}")
    print("-"*80)
    mem = perf["memory_usage"]
    print(f"RSS Memory:              {mem['rss_mb']:.2f} MB")
    print(f"Virtual Memory:          {mem['vms_mb']:.2f} MB")

    model_size = metrics.get("model_size", {})
    if model_size:
        print(f"\n{'MODEL SIZE':^80}")
        print("-"*80)
        print(f"File Size:               {model_size['megabytes']:.2f} MB ({model_size['bytes']:,} bytes)")

    print("\n" + "="*80 + "\n")


def main(args):
    print(f"\n{'='*80}")
    print(f"COMPREHENSIVE MODEL EVALUATION")
    print(f"{'='*80}\n")

    # Check if required files exist
    if not MODEL_PATH.exists():
        print(f"ERROR: Model not found at {MODEL_PATH}")
        sys.exit(1)

    if not TRAINING_DATA_FILE.exists():
        print(f"ERROR: Training dataset not found at {TRAINING_DATA_FILE}")
        sys.exit(1)

    if not METADATA_PATH.exists():
        print(f"WARNING: Metadata not found at {METADATA_PATH}")
        metadata = {}
    else:
        metadata = json.loads(METADATA_PATH.read_text())

    # Load dataset
    print(f"Loading dataset from {TRAINING_DATA_FILE}...")
    all_records = load_dataset(TRAINING_DATA_FILE)

    # Use same train/val split as training (80/20)
    import random
    random.seed(42)
    random.shuffle(all_records)
    split_idx = int(len(all_records) * 0.8)
    val_records = all_records[split_idx:]

    print(f"Validation set: {len(val_records)} samples")

    # Get model size
    model_size = get_model_size(MODEL_PATH)
    print(f"Model size: {model_size['megabytes']:.2f} MB")

    # Load tokenizer and model
    print(f"\nLoading model from {MODEL_PATH}...")
    tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL)
    model = AutoModelForSequenceClassification.from_pretrained(
        BASE_MODEL,
        num_labels=len(LABELS)
    )

    # Load trained weights
    model.load_state_dict(torch.load(MODEL_PATH, map_location=DEVICE))
    model.to(DEVICE)

    print(f"Model loaded on device: {DEVICE}")
    print(f"Model parameters: {sum(p.numel() for p in model.parameters()):,}")

    # Create dataloader
    val_dataset = HealthDataset(val_records, tokenizer)
    val_loader = DataLoader(
        val_dataset,
        batch_size=args.batch_size,
        shuffle=False,
    )

    # Run evaluation
    print(f"\nEvaluating model on {len(val_records)} validation samples...")
    mem_before = get_memory_usage()

    metrics, preds, labels, probs = evaluate_model(model, val_loader, DEVICE)

    mem_after = get_memory_usage()

    # Add additional info to metrics
    metrics["model_size"] = model_size
    metrics["num_parameters"] = sum(p.numel() for p in model.parameters())
    metrics["validation_samples"] = len(val_records)
    metrics["batch_size"] = args.batch_size
    metrics["device"] = DEVICE
    metrics["unique_labels"] = sorted(set(labels))

    # Print report
    print_evaluation_report(metrics, metadata)

    # Save detailed report
    report = {
        "model_info": {
            "architecture": BASE_MODEL,
            "model_path": str(MODEL_PATH),
            "num_parameters": metrics["num_parameters"],
            "model_size": model_size,
            "device": DEVICE,
            "labels": LABELS
        },
        "dataset_info": {
            "validation_samples": len(val_records),
            "batch_size": args.batch_size,
            "train_val_split": "80/20"
        },
        "evaluation_metrics": {
            "accuracy": metrics["accuracy"],
            "precision_weighted": metrics["precision_weighted"],
            "recall_weighted": metrics["recall_weighted"],
            "f1_weighted": metrics["f1_weighted"],
            "precision_macro": metrics["precision_macro"],
            "recall_macro": metrics["recall_macro"],
            "f1_macro": metrics["f1_macro"],
            "matthews_corrcoef": metrics["matthews_corrcoef"],
            "per_class": metrics["per_class"],
            "confusion_matrix": metrics["confusion_matrix"]
        },
        "performance_metrics": metrics["performance"],
        "predictions": {
            "predicted_labels": preds,
            "true_labels": labels,
            "probabilities": probs
        }
    }

    # Save report
    REPORT_PATH.write_text(json.dumps(report, indent=2))
    print(f"[SAVED] Detailed evaluation report: {REPORT_PATH}")

    # Show sample predictions
    print(f"\n{'SAMPLE PREDICTIONS':^80}")
    print("-"*80)
    print(f"{'True Label':<30} {'Predicted':<30} {'Confidence':>15}")
    print("-"*80)

    for i in range(min(10, len(labels))):
        true_label = LABELS[labels[i]]
        pred_label = LABELS[preds[i]]
        confidence = probs[i][preds[i]]
        match_indicator = "[CORRECT]" if true_label == pred_label else "[WRONG]"
        print(f"{true_label:<30} {pred_label:<30} {confidence:>14.4f} {match_indicator}")

    print("\n" + "="*80 + "\n")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Evaluate trained health program classifier")
    parser.add_argument('--batch-size', type=int, default=16, help="Batch size for evaluation")
    args = parser.parse_args()

    main(args)
