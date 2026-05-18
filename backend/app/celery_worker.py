from celery import Celery

from app.core.config import settings

celery_app = Celery(
    "hayotiy_ilm",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.REDIS_URL,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Tashkent",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutes
    task_soft_time_limit=15 * 60,  # 15 minutes
)


@celery_app.task(name="process_quiz_submission")
def process_quiz_submission(user_id: str, quiz_id: str, answers: list, score: int, total: int):
    """
    Background task to process a quiz submission.
    This runs asynchronously via Celery to prevent DB write-locks
    during high-concurrency periods.
    """
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    # Sync engine for Celery workers (they don't use async)
    engine = create_engine(settings.DATABASE_URL_SYNC)
    Session = sessionmaker(bind=engine)
    session = Session()

    try:
        # Record the attempt in a quiz_attempts table (future)
        # For now, this is a placeholder for post-processing logic:
        # - Update user scores
        # - Trigger leaderboard updates
        # - Generate performance analytics
        # - Send Telegram notifications via bot

        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()

    return {
        "user_id": user_id,
        "quiz_id": quiz_id,
        "score": score,
        "total": total,
        "percentage": round((score / total) * 100, 2) if total > 0 else 0,
        "status": "processed",
    }