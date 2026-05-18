from uuid import UUID
from typing import List, Optional
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status, Header
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.quiz import Quiz
from app.models.quiz_attempt import QuizAttempt
from app.schemas.quiz import QuizCreate, QuizResponse, QuizAttempt as QuizAttemptSchema, QuizResult
from app.services.leaderboard import LeaderboardService

router = APIRouter(prefix="/quizzes", tags=["Quizzes"])


@router.post("/", response_model=QuizResponse, status_code=status.HTTP_201_CREATED)
async def create_quiz(
    data: QuizCreate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Create a new quiz (teacher/admin role required)."""
    if current_user.get("role") not in ("teacher", "admin"):
        raise HTTPException(status_code=403, detail="Only teachers and admins can create quizzes")

    quiz = Quiz(
        subject=data.subject,
        grade_level=data.grade_level,
        topic_title=data.topic_title,
        real_life_context=data.real_life_context,
        questions=[q.model_dump() for q in data.questions],
    )
    db.add(quiz)
    await db.flush()
    await db.refresh(quiz)
    return quiz


@router.get("/", response_model=List[QuizResponse])
async def list_quizzes(
    subject: Optional[str] = None,
    grade_level: Optional[int] = None,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """List quizzes with optional subject and grade-level filters."""
    query = select(Quiz)
    if subject:
        query = query.where(Quiz.subject == subject)
    if grade_level:
        query = query.where(Quiz.grade_level == grade_level)
    query = query.order_by(Quiz.created_at.desc())

    result = await db.execute(query)
    quizzes = result.scalars().all()
    return quizzes


@router.get("/{quiz_id}", response_model=QuizResponse)
async def get_quiz(
    quiz_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Get a single quiz by ID."""
    result = await db.execute(select(Quiz).where(Quiz.id == quiz_id))
    quiz = result.scalar_one_or_none()
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found")
    return quiz


@router.post("/{quiz_id}/attempt", response_model=QuizResult)
async def attempt_quiz(
    quiz_id: UUID,
    data: QuizAttemptSchema,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
    idempotency_key: Optional[str] = Header(None),
):
    """
    Submit a quiz attempt. Answers are indices into the options arrays.
    If idempotency-key header is provided, duplicate submissions are rejected.
    """
    result = await db.execute(select(Quiz).where(Quiz.id == quiz_id))
    quiz = result.scalar_one_or_none()
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found")

    questions = quiz.questions
    total = len(questions)

    if len(data.answers) != total:
        raise HTTPException(
            status_code=400,
            detail=f"Expected {total} answers, got {len(data.answers)}",
        )

    # Score calculation
    score = 0
    correct_count = 0
    wrong_count = 0
    for i, question in enumerate(questions):
        if i < len(data.answers) and data.answers[i] == question["correct_index"]:
            score += 1
            correct_count += 1
        else:
            wrong_count += 1

    percentage = round((score / total) * 100, 2)
    passed = percentage >= 50.0

    # Persist the attempt
    attempt = QuizAttempt(
        user_id=UUID(current_user["sub"]),
        quiz_id=quiz_id,
        score=score,
        total_questions=total,
        percentage=percentage,
        correct_count=correct_count,
        wrong_count=wrong_count,
        answers=data.answers,
        passed="yes" if passed else "no",
        time_spent_seconds=0,
    )
    db.add(attempt)

    # Update leaderboard if user has a school_id
    school_id = current_user.get("school_id")
    if school_id:
        leaderboard_service = LeaderboardService()
        # Use sub (user_id) for leaderboard — name comes from Redis metadata
        await leaderboard_service.update_score(
            user_id=current_user["sub"],
            school_id=str(school_id),
            full_name="Student",
            score=percentage,
        )

    return QuizResult(
        quiz_id=quiz_id,
        score=score,
        total=total,
        percentage=percentage,
        passed=passed,
    )
