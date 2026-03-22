"""
database.py — SQLite setup via SQLAlchemy (synchronous, lightweight)
"""

import sqlite3
from datetime import datetime
from pathlib import Path
from loguru import logger

from config import DB_PATH


# ─────────────────────────────────────────────────────────────
#  Schema DDL
# ─────────────────────────────────────────────────────────────
_CREATE_HISTORY = """
CREATE TABLE IF NOT EXISTS classification_history (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    filename        TEXT    NOT NULL DEFAULT '',
    raw_text        TEXT    NOT NULL DEFAULT '',
    primary_label   TEXT    NOT NULL,
    confidence      REAL    NOT NULL,
    all_scores_json TEXT    NOT NULL DEFAULT '{}',
    method          TEXT    NOT NULL DEFAULT 'distilbert',
    created_at      TEXT    NOT NULL
)
"""

_CREATE_UPLOADS = """
CREATE TABLE IF NOT EXISTS uploads (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    filename    TEXT    NOT NULL,
    size_bytes  INTEGER NOT NULL,
    created_at  TEXT    NOT NULL
)
"""


def get_connection() -> sqlite3.Connection:
    """Return a thread-safe connection to the SQLite database."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create tables if they don't exist."""
    conn = get_connection()
    conn.execute(_CREATE_HISTORY)
    conn.execute(_CREATE_UPLOADS)
    conn.commit()
    conn.close()
    logger.info(f"Database initialised at {DB_PATH}")


# ─────────────────────────────────────────────────────────────
#  CRUD helpers
# ─────────────────────────────────────────────────────────────
import json

def insert_classification(
    filename: str,
    raw_text: str,
    primary_label: str,
    confidence: float,
    all_scores: list,
    method: str,
) -> int:
    conn = get_connection()
    now  = datetime.utcnow().isoformat()
    scores_json = json.dumps([s.dict() if hasattr(s, "dict") else s for s in all_scores])
    cur = conn.execute(
        """INSERT INTO classification_history
           (filename, raw_text, primary_label, confidence, all_scores_json, method, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (filename, raw_text[:1000], primary_label, confidence, scores_json, method, now),
    )
    conn.commit()
    row_id = cur.lastrowid
    conn.close()
    return row_id


def get_history(limit: int = 20) -> list[dict]:
    conn = get_connection()
    cur  = conn.execute(
        """SELECT id, filename, primary_label, confidence, method, created_at
           FROM classification_history
           ORDER BY id DESC LIMIT ?""",
        (limit,),
    )
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def get_label_distribution() -> dict[str, int]:
    conn  = get_connection()
    cur   = conn.execute(
        """SELECT primary_label, COUNT(*) as cnt
           FROM classification_history GROUP BY primary_label"""
    )
    dist = {row["primary_label"]: row["cnt"] for row in cur.fetchall()}
    conn.close()
    return dist


def get_avg_confidence() -> float:
    conn = get_connection()
    cur  = conn.execute("SELECT AVG(confidence) as avg_c FROM classification_history")
    row  = cur.fetchone()
    conn.close()
    return round(row["avg_c"] or 0.0, 4)


def get_total_count() -> int:
    conn = get_connection()
    cur  = conn.execute("SELECT COUNT(*) as cnt FROM classification_history")
    row  = cur.fetchone()
    conn.close()
    return row["cnt"]


def seed_demo_data():
    """Seed the DB with 6 demo records for a convincing first view."""
    demo_records = [
        ("Annual_TB_Report_2023.pdf",   "TB_Control",           0.91, "ensemble_zero_shot+keyword_boost"),
        ("UIP_Coverage_Analysis.pdf",   "Immunization",         0.88, "ensemble_zero_shot+keyword_boost"),
        ("NMHP_District_Plan.pdf",      "Mental_Health",        0.85, "ensemble_zero_shot+keyword_boost"),
        ("Malaria_Surveillance_Q2.pdf", "Vector_Borne_Disease", 0.93, "ensemble_zero_shot+keyword_boost"),
        ("BCG_DPT_Coverage_State.pdf",  "Immunization",         0.82, "ensemble_zero_shot+keyword_boost"),
        ("MDR_TB_Outcomes_Study.pdf",   "TB_Control",           0.87, "ensemble_zero_shot+keyword_boost"),
        ("Dengue_IRS_Campaign.pdf",     "Vector_Borne_Disease", 0.90, "ensemble_zero_shot+keyword_boost"),
        ("Tele_MANAS_Review.pdf",       "Mental_Health",        0.79, "ensemble_zero_shot+keyword_boost"),
    ]
    conn = get_connection()
    count = conn.execute("SELECT COUNT(*) as c FROM classification_history").fetchone()["c"]
    if count == 0:
        for filename, label, conf, method in demo_records:
            now = datetime.utcnow().isoformat()
            conn.execute(
                """INSERT INTO classification_history
                   (filename, raw_text, primary_label, confidence, all_scores_json, method, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (filename, f"Demo record for {label}", label, conf, "[]", method, now),
            )
        conn.commit()
        logger.success(f"Seeded {len(demo_records)} demo records")
    conn.close()
