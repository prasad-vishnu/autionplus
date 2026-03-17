"""
Dashboard routes — authenticated users only.
Returns summary statistics shown on the landing page.
"""
from fastapi import APIRouter, Depends

from backend.database import get_connection
from backend.dependencies import get_current_user

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/stats")
def get_stats(current_user: dict = Depends(get_current_user)):
    """Return aggregate player auction statistics for the dashboard KPI cards."""
    con = get_connection()
    try:
        # These queries will expand as the player tables are added.
        # For now return structured placeholder data so the frontend renders.
        total_players_count = con.execute(
            "SELECT COUNT(*) FROM users"   # placeholder until player table exists
        ).fetchone()[0]

        user_count = con.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    finally:
        con.close()

    return {
        "total_players": 0,
        "critical": 0,
        "high": 0,
        "medium": 0,
        "low": 0,
        "total_users": user_count,
        "open_items": 0,
        "resolved_items": 0,
    }
