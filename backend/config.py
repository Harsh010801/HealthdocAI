"""
config.py — Central configuration for the health program classifier
"""

from pathlib import Path
import torch

# ─────────────────────────────────────────────────────────────
#  Paths
# ─────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
MODEL_DIR = BASE_DIR / "models"
DB_PATH = BASE_DIR / "classification_history.db"

# Training data
TRAINING_DATA_PATH = DATA_DIR / "training_dataset.jsonl"
RAW_REPORTS_DIR = DATA_DIR / "raw_reports" / "official"
PARSED_TEXT_DIR = DATA_DIR / "parsed_text"

# Taxonomy
TAXONOMY_PATH = DATA_DIR / "label_hierarchy.json"

# ─────────────────────────────────────────────────────────────
#  Model configuration
# ─────────────────────────────────────────────────────────────
BASE_MODEL = "distilbert-base-uncased"
MAX_SEQ_LEN = 512

# Device
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

# ─────────────────────────────────────────────────────────────
#  Labels (Top-level categories)
# ─────────────────────────────────────────────────────────────
TOP_LEVEL_LABELS = [
    "TB_Control",
    "Immunization",
    "Mental_Health",
    "Vector_Borne_Disease"
]

# ─────────────────────────────────────────────────────────────
#  Text processing
# ─────────────────────────────────────────────────────────────
MAX_CHUNK_SIZE = 200        # words per chunk
CHUNK_OVERLAP = 50          # overlapping words between chunks

# Keyword-based confidence boosting
KEYWORD_BOOST = 0.15        # additive boost per log(count) of keyword matches
CONFIDENCE_THRESHOLD = 0.6  # minimum confidence to accept prediction

# ─────────────────────────────────────────────────────────────
#  Training hyperparameters
# ─────────────────────────────────────────────────────────────
DEFAULT_EPOCHS = 5
DEFAULT_BATCH_SIZE = 8
DEFAULT_LR = 2e-5

# ─────────────────────────────────────────────────────────────
#  Logging
# ─────────────────────────────────────────────────────────────
LOG_LEVEL = "INFO"

# Ensure directories exist
MODEL_DIR.mkdir(parents=True, exist_ok=True)
DATA_DIR.mkdir(parents=True, exist_ok=True)
PARSED_TEXT_DIR.mkdir(parents=True, exist_ok=True)
