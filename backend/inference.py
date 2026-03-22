#!/usr/bin/env python3
"""
inference.py - Simplified inference module for trained DistilBERT classifier
Loads model_best.pt and provides simple classification API
"""

import time
from pathlib import Path
from typing import Dict, List, Optional
import json

import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification
import numpy as np

# Paths
BACKEND_DIR = Path(__file__).parent
MODEL_DIR = BACKEND_DIR / "models"
MODEL_PATH = MODEL_DIR / "model_best.pt"
METADATA_PATH = MODEL_DIR / "metadata.json"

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


class HealthDocumentClassifier:
    """
    Simple classifier for health program documents.
    Loads the trained DistilBERT model and provides inference API.
    """

    def __init__(self, model_path: Optional[Path] = None):
        """
        Initialize the classifier.

        Args:
            model_path: Path to model weights file (default: model_best.pt)
        """
        self.model_path = model_path or MODEL_PATH
        self.tokenizer = None
        self.model = None
        self.metadata = {}
        self._load_model()

    def _load_model(self):
        """Load tokenizer and model."""
        if not self.model_path.exists():
            raise FileNotFoundError(f"Model not found at {self.model_path}")

        # Load metadata if available
        if METADATA_PATH.exists():
            self.metadata = json.loads(METADATA_PATH.read_text())

        # Load tokenizer
        self.tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL)

        # Load model structure
        self.model = AutoModelForSequenceClassification.from_pretrained(
            BASE_MODEL,
            num_labels=len(LABELS)
        )

        # Load trained weights
        state_dict = torch.load(self.model_path, map_location=DEVICE)
        self.model.load_state_dict(state_dict)
        self.model.to(DEVICE)
        self.model.eval()

        print(f"[INFO] Model loaded from {self.model_path}")
        print(f"[INFO] Device: {DEVICE}")
        print(f"[INFO] Labels: {', '.join(LABELS)}")

    def classify_text(self, text: str) -> Dict:
        """
        Classify a single text document.

        Args:
            text: Document text to classify

        Returns:
            Dictionary with classification results
        """
        start_time = time.time()

        # Tokenize
        inputs = self.tokenizer(
            text,
            max_length=MAX_SEQ_LEN,
            padding="max_length",
            truncation=True,
            return_tensors="pt",
        )
        inputs = {k: v.to(DEVICE) for k, v in inputs.items()}

        # Inference
        with torch.no_grad():
            outputs = self.model(**inputs)
            logits = outputs.logits
            probs = torch.softmax(logits, dim=1).squeeze().cpu().numpy()

        # Get predictions
        predicted_idx = int(np.argmax(probs))
        predicted_label = LABELS[predicted_idx]
        confidence = float(probs[predicted_idx])

        # Build result
        all_scores = [
            {
                "label": LABELS[i],
                "confidence": float(probs[i]),
                "percentage": f"{float(probs[i]) * 100:.2f}%"
            }
            for i in range(len(LABELS))
        ]
        all_scores.sort(key=lambda x: x["confidence"], reverse=True)

        inference_time = time.time() - start_time

        return {
            "predicted_label": predicted_label,
            "confidence": confidence,
            "confidence_percentage": f"{confidence * 100:.2f}%",
            "all_scores": all_scores,
            "text_preview": text[:200] + "..." if len(text) > 200 else text,
            "text_length": len(text),
            "inference_time_ms": round(inference_time * 1000, 2),
            "device": DEVICE,
            "model": BASE_MODEL
        }

    def classify_batch(self, texts: List[str], batch_size: int = 16) -> List[Dict]:
        """
        Classify multiple texts in batches.

        Args:
            texts: List of document texts
            batch_size: Batch size for processing

        Returns:
            List of classification results
        """
        results = []

        for i in range(0, len(texts), batch_size):
            batch_texts = texts[i:i + batch_size]

            # Tokenize batch
            inputs = self.tokenizer(
                batch_texts,
                max_length=MAX_SEQ_LEN,
                padding="max_length",
                truncation=True,
                return_tensors="pt",
            )
            inputs = {k: v.to(DEVICE) for k, v in inputs.items()}

            # Inference
            start_time = time.time()
            with torch.no_grad():
                outputs = self.model(**inputs)
                logits = outputs.logits
                probs = torch.softmax(logits, dim=1).cpu().numpy()

            inference_time = time.time() - start_time

            # Process each result
            for j, text in enumerate(batch_texts):
                predicted_idx = int(np.argmax(probs[j]))
                predicted_label = LABELS[predicted_idx]
                confidence = float(probs[j][predicted_idx])

                all_scores = [
                    {
                        "label": LABELS[k],
                        "confidence": float(probs[j][k]),
                        "percentage": f"{float(probs[j][k]) * 100:.2f}%"
                    }
                    for k in range(len(LABELS))
                ]
                all_scores.sort(key=lambda x: x["confidence"], reverse=True)

                results.append({
                    "predicted_label": predicted_label,
                    "confidence": confidence,
                    "confidence_percentage": f"{confidence * 100:.2f}%",
                    "all_scores": all_scores,
                    "text_preview": text[:200] + "..." if len(text) > 200 else text,
                    "text_length": len(text),
                    "inference_time_ms": round((inference_time / len(batch_texts)) * 1000, 2),
                    "device": DEVICE,
                    "model": BASE_MODEL,
                    "batch_index": i + j
                })

        return results

    def get_model_info(self) -> Dict:
        """Get model information and metadata."""
        return {
            "model_path": str(self.model_path),
            "base_model": BASE_MODEL,
            "device": DEVICE,
            "labels": LABELS,
            "num_labels": len(LABELS),
            "max_sequence_length": MAX_SEQ_LEN,
            "metadata": self.metadata
        }


# Singleton instance
_classifier_instance: Optional[HealthDocumentClassifier] = None


def get_classifier() -> HealthDocumentClassifier:
    """Get or create classifier singleton instance."""
    global _classifier_instance
    if _classifier_instance is None:
        _classifier_instance = HealthDocumentClassifier()
    return _classifier_instance


if __name__ == "__main__":
    # Test the classifier
    print("Testing HealthDocumentClassifier...\n")

    classifier = get_classifier()

    # Test text
    test_text = """
    National Vector Borne Disease Control Programme (NVBDCP) focuses on the
    prevention and control of vector-borne diseases like malaria, dengue,
    chikungunya, and lymphatic filariasis. The programme uses strategies like
    IRS (Indoor Residual Spraying), LLIN (Long Lasting Insecticidal Nets),
    and larvicide application to control mosquito populations.
    """

    result = classifier.classify_text(test_text)

    print("Classification Result:")
    print(f"  Predicted Label: {result['predicted_label']}")
    print(f"  Confidence: {result['confidence_percentage']}")
    print(f"  Inference Time: {result['inference_time_ms']} ms")
    print(f"\n  All Scores:")
    for score in result['all_scores']:
        print(f"    - {score['label']}: {score['percentage']}")
