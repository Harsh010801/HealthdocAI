"""
routers/dashboard.py — Statistics, history, and distribution endpoints
"""

from fastapi import APIRouter
from loguru import logger
from datetime import datetime

from schemas import DashboardStats, HistoryItem
from database import get_history, get_label_distribution, get_avg_confidence, get_total_count

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get(
    "/stats",
    response_model=DashboardStats,
    summary="Get aggregated classification statistics",
)
async def get_stats():
    try:
        history_rows  = get_history(limit=10)
        distribution  = get_label_distribution()
        avg_conf      = get_avg_confidence()
        total         = get_total_count()

        recent = [
            HistoryItem(
                id=r["id"],
                filename=r["filename"],
                primary_label=r["primary_label"],
                confidence=r["confidence"],
                created_at=datetime.fromisoformat(r["created_at"]),
                method=r["method"],
            )
            for r in history_rows
        ]

        return DashboardStats(
            total_classified=total,
            label_distribution=distribution,
            avg_confidence=avg_conf,
            recent_items=recent,
        )
    except Exception as exc:
        logger.exception("dashboard/stats error")
        from fastapi import HTTPException
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/history", summary="Paginated classification history")
async def get_history_endpoint(limit: int = 20):
    rows = get_history(limit=min(limit, 100))
    return {"success": True, "items": rows, "count": len(rows)}


@router.get("/distribution", summary="Label count distribution for charts")
async def get_distribution():
    dist = get_label_distribution()
    return {"success": True, "distribution": dist}
