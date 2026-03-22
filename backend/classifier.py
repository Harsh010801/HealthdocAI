"""
classifier.py — DistilBERT-based health domain classifier
Supports: zero-shot (pre-trained), fine-tuned checkpoint, keyword-only fallback
"""

from __future__ import annotations

import json
import time
import re
from pathlib import Path
from typing import Optional
from loguru import logger

import torch
from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification,
    pipeline,
)

from config import (
    MODEL_DIR, BASE_MODEL, DEVICE, MAX_SEQ_LEN,
    CONFIDENCE_THRESHOLD, TOP_LEVEL_LABELS, TAXONOMY_PATH,
)

try:
    from text_processor import get_processor
except ImportError:
    from .text_processor import get_processor

try:
    from schemas import (
        ClassificationResult,
        LabelScore,
        SubLabelInfo,
        HierarchicalResult,
        HierarchyPathNode,
    )
except ImportError:
    from .schemas import (
        ClassificationResult,
        LabelScore,
        SubLabelInfo,
        HierarchicalResult,
        HierarchyPathNode,
    )


# ─────────────────────────────────────────────────────────────
#  Taxonomy metadata loader
# ─────────────────────────────────────────────────────────────
def _load_label_meta() -> dict:
    """Returns label_id, display_name, colour, icon for each top-level label."""
    if not TAXONOMY_PATH.exists():
        return {}
    taxonomy = json.loads(TAXONOMY_PATH.read_text(encoding="utf-8"))
    hierarchy = taxonomy.get("hierarchy", {})
    return {
        k: {
            "label_id":    v.get("label_id", i),
            "display_name": v.get("display_name", k),
            "colour":      v.get("color", "#888"),
            "icon":        v.get("icon", "🏥"),
            "keywords":    v.get("keywords", []),
        }
        for i, (k, v) in enumerate(hierarchy.items())
    }


def _load_taxonomy() -> dict:
    if not TAXONOMY_PATH.exists():
        return {}
    try:
        taxonomy = json.loads(TAXONOMY_PATH.read_text(encoding="utf-8"))
        return taxonomy.get("hierarchy", {})
    except Exception as exc:
        logger.warning(f"Failed to load taxonomy hierarchy: {exc}")
        return {}


# ─────────────────────────────────────────────────────────────
#  Core classifier
# ─────────────────────────────────────────────────────────────
class HealthClassifier:
    """
    Multi-mode classifier:

      "fine_tuned"  — loads saved checkpoint from MODEL_DIR
      "zero_shot"   — uses facebook/bart-large-mnli (no training needed)
      "keyword"     — keyword-only fallback (always available)
    """

    # Human-readable descriptions used in zero-shot prompting
    _LABEL_DESCRIPTIONS = {
        "TB_Control":           "Tuberculosis control, NTEP, RNTCP, ACF, MDR-TB, Ni-kshay, DOT therapy",
        "Immunization":         "Immunization, vaccination, UIP, polio, BCG, DPT, maternal health, JSY, MCTS",
        "Mental_Health":        "Mental health, NMHP, DMHP, Tele-MANAS, psychiatry, counselling, depression, schizophrenia",
        "Vector_Borne_Disease": "Vector-borne disease, malaria, dengue, filariasis, NVBDCP, IRS, LLIN, mosquito, larvicide",
    }

    def __init__(self, mode: str = "auto"):
        self.mode = mode
        self.tokenizer = None
        self.model = None
        self.zs_pipeline = None  # zero-shot
        self._label_meta = _load_label_meta()
        self._taxonomy = _load_taxonomy()
        self._processor = get_processor()
        self._initialise(mode)

    # ── Initialisation ────────────────────────────────────────
    def _initialise(self, mode: str):
        # Resolve "auto" mode
        if mode == "auto":
            if (MODEL_DIR / "config.json").exists():
                mode = "fine_tuned"
                logger.info("HealthClassifier: using fine-tuned checkpoint")
            else:
                mode = "zero_shot"
                logger.info("HealthClassifier: no checkpoint found, using zero-shot")

        self.mode = mode

        if mode == "fine_tuned":
            self._load_fine_tuned()
        elif mode == "zero_shot":
            self._load_zero_shot()
        else:
            logger.warning("HealthClassifier: keyword-only mode")

    def _load_fine_tuned(self):
        try:
            self.tokenizer = AutoTokenizer.from_pretrained(str(MODEL_DIR))
            self.model = AutoModelForSequenceClassification.from_pretrained(
                str(MODEL_DIR)
            )
            self.model.to(DEVICE)
            self.model.eval()
            logger.success(f"Fine-tuned model loaded from {MODEL_DIR} on {DEVICE}")
        except Exception as exc:
            logger.error(f"Could not load fine-tuned model: {exc} — falling back to zero-shot")
            self.mode = "zero_shot"
            self._load_zero_shot()

    def _load_zero_shot(self):
        try:
            self.zs_pipeline = pipeline(
                "zero-shot-classification",
                model="cross-encoder/nli-MiniLM2-L6-H768",  # lighter than bart-large
                device=0 if DEVICE == "cuda" else -1,
            )
            logger.success("Zero-shot pipeline loaded")
        except Exception as exc:
            logger.error(f"Zero-shot pipeline failed: {exc} — keyword-only fallback")
            self.mode = "keyword"

    # ── Inference ─────────────────────────────────────────────
    def classify(self, text: str, apply_boost: bool = True) -> ClassificationResult:
        t0 = time.perf_counter()

        # 1. Get raw model probabilities
        if self.mode == "fine_tuned":
            raw_probs = self._infer_fine_tuned(text)
        elif self.mode == "zero_shot":
            raw_probs = self._infer_zero_shot(text)
        else:
            raw_probs = {lbl: 1 / len(TOP_LEVEL_LABELS) for lbl in TOP_LEVEL_LABELS}

        # 2. Keyword boost
        kw_hits = self._processor.keyword_hits(text)
        if apply_boost:
            boosted_probs = self._processor.apply_keyword_boost(raw_probs, kw_hits)
        else:
            boosted_probs = raw_probs

        # 3. Build result
        kw_by_label = {h.label: (h.keyword, h.boost) for h in kw_hits}
        scores = self._build_scores(boosted_probs, raw_probs, kw_by_label, text)
        primary = max(scores, key=lambda s: s.confidence)

        elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)

        return ClassificationResult(
            primary_label=primary.label,
            primary_label_id=primary.label_id,
            confidence=primary.confidence,
            all_scores=scores,
            method=f"{self.mode}+keyword_boost" if apply_boost else self.mode,
            processing_time_ms=elapsed_ms,
            text_preview=text[:200],
        )

    def classify_batch(self, texts: list[str], apply_boost: bool = True) -> list[ClassificationResult]:
        """Classify a batch of independent text inputs."""
        if not texts:
            return []
        return [self.classify(text=t, apply_boost=apply_boost) for t in texts]

    def classify_hierarchical(self, text: str, apply_boost: bool = True) -> HierarchicalResult:
        """Classify text and map the result into taxonomy hierarchy levels."""
        flat = self.classify(text=text, apply_boost=apply_boost)
        path_labels = self._build_hierarchy_path(flat.primary_label, text)
        path = [HierarchyPathNode(name=name, level=idx) for idx, name in enumerate(path_labels)]
        return HierarchicalResult(
            flat_result=flat,
            hierarchy_path=path,
            confidence_band=self._confidence_band(flat.confidence),
        )

    def classify_chunks(self, chunks: list, apply_boost: bool = True) -> ClassificationResult:
        """
        Classify multiple text chunks and ensemble by probability averaging.
        """
        if not chunks:
            raise ValueError("Empty chunk list")

        # Accumulate probabilities
        acc: dict[str, float] = {lbl: 0.0 for lbl in TOP_LEVEL_LABELS}
        t0 = time.perf_counter()

        for chunk in chunks:
            text = chunk.text if hasattr(chunk, "text") else str(chunk)
            if self.mode == "fine_tuned":
                probs = self._infer_fine_tuned(text)
            elif self.mode == "zero_shot":
                probs = self._infer_zero_shot(text)
            else:
                probs = {lbl: 1 / len(TOP_LEVEL_LABELS) for lbl in TOP_LEVEL_LABELS}

            kw_hits = self._processor.keyword_hits(text)
            if apply_boost:
                probs = self._processor.apply_keyword_boost(probs, kw_hits)

            for lbl, p in probs.items():
                acc[lbl] += p

        # Average
        n = len(chunks)
        averaged = {lbl: round(v / n, 6) for lbl, v in acc.items()}

        # Normalise
        total = sum(averaged.values())
        if total > 0:
            averaged = {k: round(v / total, 6) for k, v in averaged.items()}

        # Final keyword hits on full document (first 2000 chars)
        full_text = " ".join(
            (c.text if hasattr(c, "text") else str(c)) for c in chunks
        )[:2000]
        kw_hits = self._processor.keyword_hits(full_text)
        kw_by_label = {h.label: (h.keyword, h.boost) for h in kw_hits}

        scores = self._build_scores(averaged, averaged, kw_by_label, full_text)
        primary = max(scores, key=lambda s: s.confidence)
        elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)

        return ClassificationResult(
            primary_label=primary.label,
            primary_label_id=primary.label_id,
            confidence=primary.confidence,
            all_scores=scores,
            method=f"ensemble_{self.mode}+keyword_boost",
            processing_time_ms=elapsed_ms,
            text_preview=full_text[:200],
        )

    # ── Model inference helpers ───────────────────────────────
    def _infer_fine_tuned(self, text: str) -> dict[str, float]:
        assert self.tokenizer and self.model
        inputs = self.tokenizer(
            text,
            truncation=True,
            max_length=MAX_SEQ_LEN,
            return_tensors="pt",
        ).to(DEVICE)

        with torch.no_grad():
            logits = self.model(**inputs).logits

        probs = torch.softmax(logits, dim=-1).squeeze().tolist()

        # Use id2label from model config
        id2label = self.model.config.id2label
        return {id2label[i]: probs[i] for i in range(len(probs))}

    def _infer_zero_shot(self, text: str) -> dict[str, float]:
        assert self.zs_pipeline
        candidate_labels = list(self._LABEL_DESCRIPTIONS.values())
        result = self.zs_pipeline(
            text[:1024],              # MNLI models usually cap at 512+ tokens
            candidate_labels=candidate_labels,
            multi_label=False,
        )

        # Map back description → label key
        desc_to_label = {v: k for k, v in self._LABEL_DESCRIPTIONS.items()}
        probs: dict[str, float] = {}
        for lbl_desc, score in zip(result["labels"], result["scores"]):
            label_key = desc_to_label.get(lbl_desc, lbl_desc)
            probs[label_key] = score

        # Normalise to ensure all 4 labels present
        for lbl in TOP_LEVEL_LABELS:
            probs.setdefault(lbl, 0.0)

        total = sum(probs.values()) or 1
        return {k: round(v / total, 6) for k, v in probs.items()}

    # ── Score construction ────────────────────────────────────
    def _build_scores(
        self,
        probs: dict[str, float],
        raw_probs: dict[str, float],
        kw_by_label: dict[str, tuple],
        text: str,
    ) -> list[LabelScore]:
        scores = []
        for lbl in TOP_LEVEL_LABELS:
            meta = self._label_meta.get(lbl, {})
            kw_info = kw_by_label.get(lbl, ("", 0.0))
            scores.append(LabelScore(
                label=lbl,
                label_id=meta.get("label_id", 0),
                display_name=meta.get("display_name", lbl),
                confidence=round(probs.get(lbl, 0.0), 4),
                colour=meta.get("colour", "#888"),
                icon=meta.get("icon", "🏥"),
                keyword_boost=round(kw_info[1], 4),
                matched_keywords=[kw_info[0]] if kw_info[0] else [],
                sub_labels=[],
            ))
        return sorted(scores, key=lambda s: s.confidence, reverse=True)

    def _build_hierarchy_path(self, top_label: str, text: str) -> list[str]:
        """Greedily follow children with strongest keyword match counts."""
        path = [top_label]
        node = self._taxonomy.get(top_label, {})
        text_lower = text.lower()

        while isinstance(node, dict):
            children = node.get("children", {}) if node else {}
            if not children:
                break

            best_child = None
            best_count = 0
            for child_key, child_data in children.items():
                keywords = child_data.get("keywords", [])
                hit_count = 0
                for kw in keywords:
                    pattern = rf"\b{re.escape(kw.lower())}\b"
                    hit_count += len(re.findall(pattern, text_lower))
                if hit_count > best_count:
                    best_count = hit_count
                    best_child = child_key

            if not best_child or best_count == 0:
                break

            path.append(best_child)
            node = children[best_child]

        return path

    @staticmethod
    def _confidence_band(confidence: float) -> str:
        if confidence > 0.85:
            return "High"
        if confidence >= 0.6:
            return "Medium"
        return "Low"


# ─────────────────────────────────────────────────────────────
#  Module-level singleton (lazy)
# ─────────────────────────────────────────────────────────────
_classifier: Optional[HealthClassifier] = None

def get_classifier() -> HealthClassifier:
    global _classifier
    if _classifier is None:
        _classifier = HealthClassifier(mode="auto")
    return _classifier
