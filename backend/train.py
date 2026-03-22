"""
train.py — Fine-tuning DistilBERT on the health domain JSONL dataset
Usage:  python train.py [--epochs 5] [--batch_size 8]
"""

import argparse
import json
import random
from pathlib import Path

import torch
from torch.utils.data import Dataset, DataLoader
from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification,
    get_linear_schedule_with_warmup,
)
from torch.optim import AdamW
from loguru import logger
from sklearn.metrics import classification_report, accuracy_score
import numpy as np

from config import (
    MODEL_DIR, BASE_MODEL, MAX_SEQ_LEN, DEVICE,
    TOP_LEVEL_LABELS, TRAINING_DATA_PATH
)

# ─────────────────────────────────────────────────────────────
#  Dataset
# ─────────────────────────────────────────────────────────────
class HealthDataset(Dataset):
    def __init__(self, records: list[dict], tokenizer, max_len: int):
        self.records   = records
        self.tokenizer = tokenizer
        self.max_len   = max_len
        self.label2id  = {lbl: i for i, lbl in enumerate(TOP_LEVEL_LABELS)}

    def __len__(self):
        return len(self.records)

    def __getitem__(self, idx):
        rec   = self.records[idx]
        text  = rec["text"]
        label = rec["label"]

        enc = self.tokenizer(
            text,
            truncation=True,
            padding="max_length",
            max_length=self.max_len,
            return_tensors="pt",
        )
        return {
            "input_ids":      enc["input_ids"].squeeze(0),
            "attention_mask": enc["attention_mask"].squeeze(0),
            "labels":         torch.tensor(self.label2id[label], dtype=torch.long),
        }


# ─────────────────────────────────────────────────────────────
#  Training loop
# ─────────────────────────────────────────────────────────────
def train(args):
    logger.info(f"Loading training data from {TRAINING_DATA_PATH}")

    records = []
    with open(TRAINING_DATA_PATH, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))

    # Train/val split (80/20)
    random.seed(42)
    random.shuffle(records)
    split_idx    = int(len(records) * 0.8)
    train_records = records[:split_idx]
    val_records   = records[split_idx:]
    logger.info(f"Train: {len(train_records)}  Val: {len(val_records)}")

    label2id = {lbl: i for i, lbl in enumerate(TOP_LEVEL_LABELS)}
    id2label = {i: lbl for lbl, i in label2id.items()}

    # Load pretrained tokenizer and model
    logger.info(f"Loading base model: {BASE_MODEL}")
    tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL)
    model     = AutoModelForSequenceClassification.from_pretrained(
        BASE_MODEL,
        num_labels=len(TOP_LEVEL_LABELS),
        id2label=id2label,
        label2id=label2id,
    ).to(DEVICE)

    train_dataset = HealthDataset(train_records, tokenizer, MAX_SEQ_LEN)
    val_dataset   = HealthDataset(val_records,   tokenizer, MAX_SEQ_LEN)

    train_loader = DataLoader(train_dataset, batch_size=args.batch_size, shuffle=True)
    val_loader   = DataLoader(val_dataset,   batch_size=args.batch_size)

    optimizer = AdamW(model.parameters(), lr=args.lr, weight_decay=0.01)
    total_steps = len(train_loader) * args.epochs
    scheduler = get_linear_schedule_with_warmup(
        optimizer,
        num_warmup_steps=max(1, total_steps // 10),
        num_training_steps=total_steps,
    )

    best_val_acc = 0.0

    for epoch in range(1, args.epochs + 1):
        # ── Train epoch ──────────────────────────────────────
        model.train()
        total_loss = 0.0

        for batch in train_loader:
            input_ids      = batch["input_ids"].to(DEVICE)
            attention_mask = batch["attention_mask"].to(DEVICE)
            labels         = batch["labels"].to(DEVICE)

            optimizer.zero_grad()
            outputs = model(
                input_ids=input_ids,
                attention_mask=attention_mask,
                labels=labels,
            )
            loss = outputs.loss
            total_loss += loss.item()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
            scheduler.step()

        avg_loss = total_loss / len(train_loader)

        # ── Validation ────────────────────────────────────────
        model.eval()
        all_preds, all_labels = [], []

        with torch.no_grad():
            for batch in val_loader:
                input_ids      = batch["input_ids"].to(DEVICE)
                attention_mask = batch["attention_mask"].to(DEVICE)
                labels         = batch["labels"].to(DEVICE)

                logits = model(
                    input_ids=input_ids,
                    attention_mask=attention_mask,
                ).logits
                preds = torch.argmax(logits, dim=-1).cpu().numpy()
                all_preds.extend(preds)
                all_labels.extend(labels.cpu().numpy())

        val_acc = accuracy_score(all_labels, all_preds)
        logger.info(f"Epoch {epoch}/{args.epochs} | Loss: {avg_loss:.4f} | "
                    f"Val Acc: {val_acc:.4f}")

        # Save best
        if val_acc > best_val_acc:
            best_val_acc = val_acc
            MODEL_DIR.mkdir(parents=True, exist_ok=True)
            model.save_pretrained(str(MODEL_DIR))
            tokenizer.save_pretrained(str(MODEL_DIR))
            logger.success(f"  ✓ Best model saved (acc={val_acc:.4f})")

    # Final metrics
    logger.info("\n── Classification Report ──")
    print(classification_report(
        all_labels, all_preds,
        target_names=TOP_LEVEL_LABELS,
    ))
    logger.info(f"Training complete. Best val accuracy: {best_val_acc:.4f}")
    logger.info(f"Model saved at: {MODEL_DIR}")


# ─────────────────────────────────────────────────────────────
#  Entry point
# ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Fine-tune DistilBERT for health classification")
    parser.add_argument("--epochs",     type=int,   default=5)
    parser.add_argument("--batch_size", type=int,   default=8)
    parser.add_argument("--lr",         type=float, default=2e-5)
    args = parser.parse_args()

    train(args)
