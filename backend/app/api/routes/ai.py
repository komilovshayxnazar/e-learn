from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.services.gemini import GeminiService
from app.services.rate_limiter import RateLimiter

router = APIRouter(prefix="/ai", tags=["AI Tutor"])


class TutorRequest(BaseModel):
    topic: str
    student_question: str
    quiz_context: str = ""


class ContextRequest(BaseModel):
    subject: str
    topic: str
    grade_level: int


class AIResponse(BaseModel):
    response: str


@router.post("/tutor", response_model=AIResponse)
async def ai_tutor(
    data: TutorRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """
    Socratic AI Tutor endpoint.
    Asks guiding questions instead of giving direct answers.
    Rate-limited based on subscription status.
    """
    user_id = current_user["sub"]
    subscription = current_user.get("subscription_status", "free")

    # Rate limiting
    rate_limiter = RateLimiter()
    allowed = await rate_limiter.check_rate_limit(user_id, subscription)
    if not allowed:
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded. Free tier: 5 AI chats/hour. Upgrade for unlimited access.",
        )

    try:
        gemini = GeminiService()
        response_text = await gemini.generate_tutor_response(
            topic=data.topic,
            student_question=data.student_question,
            quiz_context=data.quiz_context,
        )
        return AIResponse(response=response_text)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"AI service error: {str(e)}",
        )


@router.post("/context", response_model=AIResponse)
async def generate_context(
    data: ContextRequest,
    current_user: dict = Depends(get_current_user),
):
    """
    Generate a "Bu hayotda nega kerak?" (Why do I need this in life?)
    real-world context explanation for any school topic.
    """
    try:
        gemini = GeminiService()
        context_text = await gemini.generate_real_life_context(
            subject=data.subject,
            topic=data.topic,
            grade_level=data.grade_level,
        )
        return AIResponse(response=context_text)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"AI service error: {str(e)}",
        )