"""
config.py — Centralised project configuration
AI-Driven Public Health Program Classification System
"""

import os
from pathlib import Path
from dotenv import load_dotenv
import torch

load_dotenv()

# ── Paths ──────────────────────────────────────────────────────────
BASE_DIR        = Path(__file__).resolve().parent
BACKEND_DIR     = BASE_DIR / "backend"
DATA_DIR        = BACKEND_DIR / "data"
MODELS_DIR      = BACKEND_DIR / "models"
SAMPLE_DIR      = BASE_DIR / "sample_reports"
UPLOAD_DIR      = BASE_DIR / "uploads"
DB_PATH         = BASE_DIR / "health_classifier.db"

# Auto-create runtime directories
for _d in (DATA_DIR, MODELS_DIR, UPLOAD_DIR):
    _d.mkdir(parents=True, exist_ok=True)

# ── Model settings ─────────────────────────────────────────────────
BASE_MODEL_NAME    = "distilbert-base-uncased"
FINE_TUNED_DIR     = str(MODELS_DIR / "health_classifier")
MAX_SEQ_LENGTH     = 512
BATCH_SIZE         = 8
NUM_EPOCHS         = 5
LEARNING_RATE      = 2e-5
WARMUP_RATIO       = 0.1
WEIGHT_DECAY       = 0.01

# ── Label hierarchy (top-level categories used for flat classification)
TOP_LEVEL_LABELS = [
    "TB_Control",
    "Immunization",
    "Mental_Health",
    "Vector_Borne_Disease",
]

NUM_LABELS = len(TOP_LEVEL_LABELS)

# ── FastAPI settings ───────────────────────────────────────────────
API_HOST    = os.getenv("API_HOST", "0.0.0.0")
API_PORT    = int(os.getenv("API_PORT", 8000))
API_RELOAD  = os.getenv("API_RELOAD", "true").lower() == "true"
CORS_ORIGINS = ["*"]  # Tighten for production

# ── PDF / text processing ──────────────────────────────────────────
MAX_CHUNK_SIZE       = 400    # tokens per chunk
CHUNK_OVERLAP        = 50     # token overlap between chunks
CONFIDENCE_THRESHOLD = 0.55   # minimum confidence to accept a label
KEYWORD_BOOST        = 0.15   # additive boost for keyword matches

# ── Taxonomy file path ─────────────────────────────────────────────
TAXONOMY_PATH = DATA_DIR / "label_hierarchy.json"
TRAINING_DATA_PATH = DATA_DIR / "training_data.jsonl"

# ── Backward-compatible aliases used by backend modules ──────────
MODEL_DIR = Path(FINE_TUNED_DIR)
BASE_MODEL = BASE_MODEL_NAME
MAX_SEQ_LEN = MAX_SEQ_LENGTH
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
