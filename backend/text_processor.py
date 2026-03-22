"""
text_processor.py — Text cleaning, chunking, and keyword-boost engine
"""

import re
import json
from pathlib import Path
from typing import NamedTuple
from loguru import logger

from config import (
    MAX_CHUNK_SIZE, CHUNK_OVERLAP, KEYWORD_BOOST, CONFIDENCE_THRESHOLD,
    TOP_LEVEL_LABELS, TAXONOMY_PATH
)


# ─────────────────────────────────────────────────────────────
#  Data models
# ─────────────────────────────────────────────────────────────
class TextChunk(NamedTuple):
    chunk_id: int
    text: str
    word_start: int     # index in original word list
    word_end: int

class KeywordHit(NamedTuple):
    label: str
    keyword: str
    count: int
    boost: float


# ─────────────────────────────────────────────────────────────
#  Keyword index builder
# ─────────────────────────────────────────────────────────────
def _build_keyword_index(taxonomy: dict) -> dict[str, list[str]]:
    """
    Flatten the taxonomy hierarchy into a dict of {label: [keywords…]}.
    Walks the full tree to collect leaf and parent keywords.
    """
    index: dict[str, list[str]] = {}

    def _walk(node_key: str, node: dict):
        kws = node.get("keywords", [])
        index.setdefault(node_key, []).extend(kws)

        for child_key, child_node in node.get("children", {}).items():
            _walk(child_key, child_node)
            # Also bubble child keywords up to parent label
            index.setdefault(node_key, []).extend(child_node.get("keywords", []))

    for label_key, label_data in taxonomy["hierarchy"].items():
        _walk(label_key, label_data)

    # Deduplicate
    return {k: list(dict.fromkeys(v)) for k, v in index.items()}


# ─────────────────────────────────────────────────────────────
#  Text processor
# ─────────────────────────────────────────────────────────────
class TextProcessor:
    """
    Handles:
      • Normalisation / cleaning of raw OCR/PDF text
      • Word-based chunking with configurable overlap
      • Keyword-based confidence boosting using taxonomy keywords
    """

    # Patterns to remove
    _HEADER_FOOTER_RE = re.compile(
        r"(page\s*\d+\s*of\s*\d+|confidential|©\s*\d{4}|"
        r"ministry of health|government of india)",
        re.IGNORECASE
    )
    _WHITESPACE_RE = re.compile(r"\s{2,}")
    _BULLET_RE     = re.compile(r"^[\u2022\u2023\u25E6\u2043\-\*]\s+", re.MULTILINE)
    _LINEBREAK_RE  = re.compile(r"[\r\n]+")

    def __init__(self):
        self._keyword_index: dict[str, list[str]] = {}
        self._load_taxonomy()

    def _load_taxonomy(self):
        if TAXONOMY_PATH.exists():
            try:
                taxonomy = json.loads(TAXONOMY_PATH.read_text(encoding="utf-8"))
                self._keyword_index = _build_keyword_index(taxonomy)
                total = sum(len(v) for v in self._keyword_index.values())
                logger.info(f"Keyword index loaded: {len(self._keyword_index)} labels, "
                            f"{total} keywords total")
            except Exception as exc:
                logger.error(f"Failed to load taxonomy: {exc}")
        else:
            logger.warning(f"Taxonomy not found at {TAXONOMY_PATH}")

    # ── Public API ────────────────────────────────────────────
    def clean(self, raw_text: str) -> str:
        """Normalise raw extracted text."""
        # Remove suspected headers / footers
        text = self._HEADER_FOOTER_RE.sub(" ", raw_text)
        # Replace line breaks with spaces
        text = self._LINEBREAK_RE.sub(" ", text)
        # Remove list bullets
        text = self._BULLET_RE.sub(" ", text)
        # Collapse whitespace
        text = self._WHITESPACE_RE.sub(" ", text)
        return text.strip()

    def chunk(self, text: str) -> list[TextChunk]:
        """
        Split text into word-bounded chunks of MAX_CHUNK_SIZE words
        with CHUNK_OVERLAP words overlap.
        """
        words = text.split()
        if not words:
            return []

        step   = MAX_CHUNK_SIZE - CHUNK_OVERLAP
        chunks = []
        idx    = 0

        while idx < len(words):
            end   = min(idx + MAX_CHUNK_SIZE, len(words))
            chunk_words = words[idx:end]
            chunk_text  = " ".join(chunk_words)
            chunks.append(TextChunk(
                chunk_id=len(chunks),
                text=chunk_text,
                word_start=idx,
                word_end=end,
            ))
            if end == len(words):
                break
            idx += step

        logger.debug(f"Chunked into {len(chunks)} chunks "
                     f"(max_words={MAX_CHUNK_SIZE}, overlap={CHUNK_OVERLAP})")
        return chunks

    def keyword_hits(self, text: str) -> list[KeywordHit]:
        """
        Count keyword matches per top-level label in the given text.
        Returns a list of KeywordHit for labels with at least one match.
        """
        text_lower = text.lower()
        hits = []

        for label in TOP_LEVEL_LABELS:
            label_kws = self._keyword_index.get(label, [])
            matched_kws: dict[str, int] = {}

            for kw in label_kws:
                # Word-boundary aware counting
                pattern = rf"\b{re.escape(kw.lower())}\b"
                count = len(re.findall(pattern, text_lower))
                if count > 0:
                    matched_kws[kw] = count

            if matched_kws:
                total_count = sum(matched_kws.values())
                # Additive boost scales with log of total count
                import math
                boost = round(KEYWORD_BOOST * math.log1p(total_count), 4)
                # Use the most-frequent keyword as the representative
                top_kw = max(matched_kws, key=matched_kws.get)
                hits.append(KeywordHit(
                    label=label,
                    keyword=top_kw,
                    count=total_count,
                    boost=boost,
                ))

        return sorted(hits, key=lambda h: h.boost, reverse=True)

    def apply_keyword_boost(
        self,
        model_probs: dict[str, float],
        keyword_hits: list[KeywordHit],
    ) -> dict[str, float]:
        """
        Combine model softmax probabilities with keyword boost scores.
        The result is re-normalised to sum to 1.
        """
        boosted = dict(model_probs)

        for hit in keyword_hits:
            if hit.label in boosted:
                boosted[hit.label] = min(1.0, boosted[hit.label] + hit.boost)

        # Normalise
        total = sum(boosted.values())
        if total > 0:
            boosted = {k: round(v / total, 6) for k, v in boosted.items()}

        return boosted


# ─────────────────────────────────────────────────────────────
#  Module-level singleton
# ─────────────────────────────────────────────────────────────
_processor: TextProcessor | None = None

def get_processor() -> TextProcessor:
    global _processor
    if _processor is None:
        _processor = TextProcessor()
    return _processor
