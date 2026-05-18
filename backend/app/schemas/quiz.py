from pydantic import BaseModel
from uuid import UUID
from datetime import datetime
from typing import List, Any, Optional


class QuestionSchema(BaseModel):
    id: int
    text: str
    options: List[str]
    correct_index: int
    explanation: Optional[str] = None


class QuizCreate(BaseModel):
    subject: str
    grade_level: int
    topic_title: str
    real_life_context: str
    questions: List[QuestionSchema]


class QuizResponse(BaseModel):
    id: UUID
    subject: str
    grade_level: int
    topic_title: str
    real_life_context: str
    questions: Any  # JSONB data returned as-is
    created_at: datetime

    class Config:
        from_attributes = True


class QuizAttempt(BaseModel):
    answers: List[int]  # List of selected option indices


class QuizResult(BaseModel):
    quiz_id: UUID
    score: int
    total: int
    percentage: float
    passed: bool


class LeaderboardEntry(BaseModel):
    user_id: UUID
    full_name: str
    score: float
    rank: int