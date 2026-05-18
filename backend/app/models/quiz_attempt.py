import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, String, Integer, Float, DateTime, ForeignKey, Text, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base


class QuizAttempt(Base):
    """
    Stores each quiz attempt by a user.
    Tracks score, wrong answers, answers, and timing.
    """
    __tablename__ = "quiz_attempts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    quiz_id = Column(UUID(as_uuid=True), ForeignKey("quizzes.id", ondelete="CASCADE"), nullable=False, index=True)
    score = Column(Integer, nullable=False)
    total_questions = Column(Integer, nullable=False)
    percentage = Column(Float, nullable=False)
    correct_count = Column(Integer, nullable=False)
    wrong_count = Column(Integer, nullable=False)
    answers = Column(JSON, nullable=False)  # Array of selected indices
    passed = Column(String(10), nullable=False, default="no")  # "yes" or "no"
    time_spent_seconds = Column(Integer, default=0)  # Optional: time spent in seconds
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    # Relationships
    user = relationship("User")
    quiz = relationship("Quiz")

    def __repr__(self):
        return f"<QuizAttempt user={self.user_id} quiz={self.quiz_id} score={self.score}/{self.total_questions}>"