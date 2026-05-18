from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.services.analytics import AnalyticsService
from app.schemas.analytics import StudentAnalyticsResponse

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/dashboard", response_model=StudentAnalyticsResponse)
async def get_student_dashboard(
    days_back: int = Query(default=30, ge=1, le=365, description="Number of days to look back"),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """
    Get the comprehensive analytics dashboard for the current student.

    Returns:
    - **skill_gap**: Overall stats (averages, streaks, improvement rate)
    - **subject_performance**: Per-subject breakdown with averages
    - **weak_topics**: Topics with >40% mistake rate + AI suggestions
    - **strong_topics**: Topics with >75% success rate
    - **daily_progress**: Performance aggregated by day
    - **performance_timeline**: Score trend over all attempts
    - **recent_attempts**: Last 20 attempts with full details
    - **total_time_spent_minutes**: Total time spent on quizzes
    """
    # Only students can view analytics
    if current_user.get("role") != "student":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only students can access analytics",
        )

    user_id = UUID(current_user["sub"])
    service = AnalyticsService(db)
    dashboard = await service.get_full_dashboard(user_id, days_back=days_back)
    return dashboard


@router.get("/subjects", response_model=list)
async def get_subject_performance(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """
    Get performance breakdown per subject (lightweight version).
    Returns just the subject performance list without full dashboard overhead.
    """
    if current_user.get("role") != "student":
        raise HTTPException(status_code=403, detail="Only students can access analytics")

    user_id = UUID(current_user["sub"])
    service = AnalyticsService(db)
    dashboard = await service.get_full_dashboard(user_id, days_back=365)
    return dashboard.subject_performance


@router.get("/weak-topics", response_model=list)
async def get_weak_topics(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """
    Get topics where the student is struggling (mistake rate >= 40%).
    Each topic includes an AI-generated learning suggestion.
    """
    if current_user.get("role") != "student":
        raise HTTPException(status_code=403, detail="Only students can access analytics")

    user_id = UUID(current_user["sub"])
    service = AnalyticsService(db)
    dashboard = await service.get_full_dashboard(user_id, days_back=365)
    return dashboard.weak_topics


@router.get("/trend", response_model=list)
async def get_performance_trend(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """
    Get the chronological performance timeline for trend visualization.
    Useful for line charts showing score progression.
    """
    if current_user.get("role") != "student":
        raise HTTPException(status_code=403, detail="Only students can access analytics")

    user_id = UUID(current_user["sub"])
    service = AnalyticsService(db)
    dashboard = await service.get_full_dashboard(user_id, days_back=365)
    return dashboard.performance_timeline