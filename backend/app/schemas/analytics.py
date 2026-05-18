from pydantic import BaseModel
from uuid import UUID
from datetime import datetime
from typing import List, Optional, Any


class SubjectPerformance(BaseModel):
    """Performance breakdown per subject."""
    subject: str
    total_attempts: int
    average_score: float
    best_score: float
    worst_score: float
    total_questions_answered: int
    total_correct: int
    total_wrong: int
    quizzes_taken: int


class WeakTopic(BaseModel):
    """Identified weak topic from wrong answers."""
    topic_title: str
    subject: str
    wrong_count: int
    total_attempts: int
    mistake_rate: float  # percentage of wrong answers
    suggested_action: str  # AI-generated suggestion


class StrengthTopic(BaseModel):
    """Identified strong topic from correct answers."""
    topic_title: str
    subject: str
    correct_count: int
    total_attempts: int
    success_rate: float


class DailyProgress(BaseModel):
    """Progress trend data point."""
    date: str  # YYYY-MM-DD
    quizzes_taken: int
    average_score: float
    total_questions: int
    correct_answers: int
    wrong_answers: int


class RecentAttempt(BaseModel):
    """Recent quiz attempt summary."""
    attempt_id: UUID
    quiz_id: UUID
    subject: str
    topic_title: str
    grade_level: int
    score: int
    total_questions: int
    percentage: float
    passed: bool
    time_spent_seconds: int
    correct_count: int
    wrong_count: int
    created_at: datetime


class PerformanceTimeline(BaseModel):
    """Timeline of scores over last N attempts."""
    attempt_number: int
    percentage: float
    subject: str
    topic_title: str
    created_at: datetime


class SkillGapAnalysis(BaseModel):
    """AI-powered skill gap analysis."""
    overall_average: float
    strongest_subject: Optional[str]
    weakest_subject: Optional[str]
    total_quizzes_taken: int
    total_attempts: int
    total_questions_answered: int
    overall_accuracy: float  # correct / total questions
    streak: int  # current pass streak
    longest_streak: int
    improvement_rate: float  # positive = improving, negative = declining


class StudentAnalyticsResponse(BaseModel):
    """Full analytics dashboard response for a student."""
    skill_gap: SkillGapAnalysis
    subject_performance: List[SubjectPerformance]
    weak_topics: List[WeakTopic]
    strong_topics: List[StrengthTopic]
    daily_progress: List[DailyProgress]
    performance_timeline: List[PerformanceTimeline]
    recent_attempts: List[RecentAttempt]
    total_time_spent_minutes: int