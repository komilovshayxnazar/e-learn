from fastapi import APIRouter, Depends, HTTPException

from app.core.security import get_current_user
from app.services.leaderboard import LeaderboardService

router = APIRouter(prefix="/leaderboard", tags=["Leaderboard"])


@router.get("/school/{school_id}")
async def school_leaderboard(
    school_id: str,
    current_user: dict = Depends(get_current_user),
):
    """Get the leaderboard for a specific school (top 100 students)."""
    leaderboard_service = LeaderboardService()
    entries = await leaderboard_service.get_school_leaderboard(school_id, limit=100)
    return {"school_id": school_id, "leaderboard": entries}


@router.get("/national")
async def national_leaderboard(
    current_user: dict = Depends(get_current_user),
):
    """Get the national leaderboard (top 100 students across all schools)."""
    leaderboard_service = LeaderboardService()
    entries = await leaderboard_service.get_national_leaderboard(limit=100)
    return {"leaderboard": entries}