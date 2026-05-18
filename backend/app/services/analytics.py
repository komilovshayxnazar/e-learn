from uuid import UUID
from datetime import datetime, timezone, timedelta
from typing import List, Optional, Tuple
from collections import defaultdict

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, desc, asc
from sqlalchemy.orm import selectinload

from app.models.quiz_attempt import QuizAttempt
from app.models.quiz import Quiz
from app.schemas.analytics import (
    SubjectPerformance,
    WeakTopic,
    StrengthTopic,
    DailyProgress,
    RecentAttempt,
    PerformanceTimeline,
    SkillGapAnalysis,
    StudentAnalyticsResponse,
)


class AnalyticsService:
    """
    Comprehensive analytics service for the student dashboard.
    Provides per-subject breakdowns, weak/strong topic detection,
    progress trends, streak tracking, and AI-powered skill gap analysis.
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_full_dashboard(
        self, user_id: UUID, days_back: int = 30
    ) -> StudentAnalyticsResponse:
        """
        Get the complete analytics dashboard for a student.
        Aggregates all data points into a single response.
        """
        # Fetch all attempts for this user with quiz info
        attempts = await self._fetch_attempts(user_id, days_back)

        if not attempts:
            return self._empty_response()

        # Compute all analytics
        subject_perf = self._compute_subject_performance(attempts)
        weak_topics = self._compute_weak_topics(attempts)
        strong_topics = self._compute_strong_topics(attempts)
        daily_progress = self._compute_daily_progress(attempts)
        timeline = self._compute_timeline(attempts)
        recent = self._build_recent_attempts(attempts)
        skill_gap = self._compute_skill_gap(attempts, subject_perf)
        total_time = sum(
            a.time_spent_seconds or 0
            for a in attempts
            if a.time_spent_seconds
        )

        return StudentAnalyticsResponse(
            skill_gap=skill_gap,
            subject_performance=subject_perf,
            weak_topics=weak_topics,
            strong_topics=strong_topics,
            daily_progress=daily_progress,
            performance_timeline=timeline,
            recent_attempts=recent,
            total_time_spent_minutes=total_time // 60,
        )

    async def _fetch_attempts(
        self, user_id: UUID, days_back: int
    ) -> List[QuizAttempt]:
        """Fetch quiz attempts with joined quiz data."""
        cutoff = datetime.now(timezone.utc) - timedelta(days=days_back)
        query = (
            select(QuizAttempt)
            .options(selectinload(QuizAttempt.quiz))
            .where(
                and_(
                    QuizAttempt.user_id == user_id,
                    QuizAttempt.created_at >= cutoff,
                )
            )
            .order_by(desc(QuizAttempt.created_at))
        )
        result = await self.db.execute(query)
        return list(result.scalars().all())

    def _compute_subject_performance(
        self, attempts: List[QuizAttempt]
    ) -> List[SubjectPerformance]:
        """Group attempts by subject and compute per-subject stats."""
        subject_data = defaultdict(lambda: {
            "total_attempts": 0,
            "scores": [],
            "total_questions": 0,
            "total_correct": 0,
            "total_wrong": 0,
            "quizzes": set(),
        })

        for attempt in attempts:
            quiz = attempt.quiz
            if not quiz:
                continue

            subj = quiz.subject
            data = subject_data[subj]
            data["total_attempts"] += 1
            data["scores"].append(attempt.percentage)
            data["total_questions"] += attempt.total_questions or len(attempt.answers)
            data["total_correct"] += attempt.correct_count
            data["total_wrong"] += attempt.wrong_count
            data["quizzes"].add(str(attempt.quiz_id))

        results = []
        for subject, data in subject_data.items():
            scores = data["scores"]
            avg = sum(scores) / len(scores) if scores else 0.0
            results.append(SubjectPerformance(
                subject=subject,
                total_attempts=data["total_attempts"],
                average_score=round(avg, 2),
                best_score=round(max(scores), 2) if scores else 0.0,
                worst_score=round(min(scores), 2) if scores else 0.0,
                total_questions_answered=data["total_questions"],
                total_correct=data["total_correct"],
                total_wrong=data["total_wrong"],
                quizzes_taken=len(data["quizzes"]),
            ))

        # Sort by total_attempts descending
        results.sort(key=lambda x: x.total_attempts, reverse=True)
        return results

    def _compute_weak_topics(
        self, attempts: List[QuizAttempt]
    ) -> List[WeakTopic]:
        """Identify topics where the student performs poorly (mistake_rate > 40%)."""
        topic_data = defaultdict(lambda: {
            "wrong": 0,
            "total": 0,
            "subject": "",
        })

        for attempt in attempts:
            quiz = attempt.quiz
            if not quiz:
                continue
            topic_data[quiz.topic_title]["wrong"] += attempt.wrong_count
            topic_data[quiz.topic_title]["total"] += (
                attempt.wrong_count + attempt.correct_count
            )
            topic_data[quiz.topic_title]["subject"] = quiz.subject

        weak_topics = []
        for title, data in topic_data.items():
            if data["total"] == 0:
                continue
            mistake_rate = (data["wrong"] / data["total"]) * 100.0
            if mistake_rate >= 40.0:  # threshold for "weak"
                weak_topics.append(WeakTopic(
                    topic_title=title,
                    subject=data["subject"],
                    wrong_count=data["wrong"],
                    total_attempts=data["total"],
                    mistake_rate=round(mistake_rate, 2),
                    suggested_action=self._generate_suggestion(
                        title, data["subject"], mistake_rate
                    ),
                ))

        weak_topics.sort(key=lambda x: x.mistake_rate, reverse=True)
        return weak_topics

    def _compute_strong_topics(
        self, attempts: List[QuizAttempt]
    ) -> List[StrengthTopic]:
        """Identify topics where the student excels (success_rate > 75%)."""
        topic_data = defaultdict(lambda: {
            "correct": 0,
            "total": 0,
            "subject": "",
        })

        for attempt in attempts:
            quiz = attempt.quiz
            if not quiz:
                continue
            topic_data[quiz.topic_title]["correct"] += attempt.correct_count
            topic_data[quiz.topic_title]["total"] += (
                attempt.correct_count + attempt.wrong_count
            )
            topic_data[quiz.topic_title]["subject"] = quiz.subject

        strong_topics = []
        for title, data in topic_data.items():
            if data["total"] == 0:
                continue
            success_rate = (data["correct"] / data["total"]) * 100.0
            if success_rate >= 75.0:  # threshold for "strong"
                strong_topics.append(StrengthTopic(
                    topic_title=title,
                    subject=data["subject"],
                    correct_count=data["correct"],
                    total_attempts=data["total"],
                    success_rate=round(success_rate, 2),
                ))

        strong_topics.sort(key=lambda x: x.success_rate, reverse=True)
        return strong_topics

    def _compute_daily_progress(
        self, attempts: List[QuizAttempt]
    ) -> List[DailyProgress]:
        """Aggregate performance by day for trend visualization."""
        daily_data = defaultdict(lambda: {
            "quizzes": 0,
            "scores": [],
            "total_q": 0,
            "correct": 0,
            "wrong": 0,
        })

        for attempt in attempts:
            day = attempt.created_at.strftime("%Y-%m-%d")
            data = daily_data[day]
            data["quizzes"] += 1
            data["scores"].append(attempt.percentage)
            data["total_q"] += attempt.total_questions or len(attempt.answers)
            data["correct"] += attempt.correct_count
            data["wrong"] += attempt.wrong_count

        results = []
        for date_str in sorted(daily_data.keys()):
            data = daily_data[date_str]
            avg = sum(data["scores"]) / len(data["scores"]) if data["scores"] else 0.0
            results.append(DailyProgress(
                date=date_str,
                quizzes_taken=data["quizzes"],
                average_score=round(avg, 2),
                total_questions=data["total_q"],
                correct_answers=data["correct"],
                wrong_answers=data["wrong"],
            ))

        return results

    def _compute_timeline(
        self, attempts: List[QuizAttempt]
    ) -> List[PerformanceTimeline]:
        """Build a chronological timeline of all attempts for score trend."""
        reversed_attempts = reversed(attempts)
        timeline = []
        for i, attempt in enumerate(reversed_attempts, start=1):
            quiz = attempt.quiz
            timeline.append(PerformanceTimeline(
                attempt_number=i,
                percentage=attempt.percentage,
                subject=quiz.subject if quiz else "Unknown",
                topic_title=quiz.topic_title if quiz else "Unknown",
                created_at=attempt.created_at,
            ))
        return timeline

    def _build_recent_attempts(
        self, attempts: List[QuizAttempt]
    ) -> List[RecentAttempt]:
        """Get the 20 most recent attempts with full details."""
        recent = []
        for attempt in attempts[:20]:
            quiz = attempt.quiz
            recent.append(RecentAttempt(
                attempt_id=attempt.id,
                quiz_id=attempt.quiz_id,
                subject=quiz.subject if quiz else "Unknown",
                topic_title=quiz.topic_title if quiz else "Unknown",
                grade_level=quiz.grade_level if quiz else 0,
                score=attempt.score,
                total_questions=attempt.total_questions or 0,
                percentage=attempt.percentage,
                passed=attempt.passed == "yes",
                time_spent_seconds=attempt.time_spent_seconds or 0,
                correct_count=attempt.correct_count,
                wrong_count=attempt.wrong_count,
                created_at=attempt.created_at,
            ))
        return recent

    def _compute_skill_gap(
        self,
        attempts: List[QuizAttempt],
        subject_perf: List[SubjectPerformance],
    ) -> SkillGapAnalysis:
        """
        Compute overall skill gap analysis including:
        - Overall averages
        - Strongest/weakest subject
        - Current and longest passing streak
        - Improvement rate (trend direction)
        """
        total_attempts = len(attempts)
        if total_attempts == 0:
            return SkillGapAnalysis(
                overall_average=0.0,
                strongest_subject=None,
                weakest_subject=None,
                total_quizzes_taken=0,
                total_attempts=0,
                total_questions_answered=0,
                overall_accuracy=0.0,
                streak=0,
                longest_streak=0,
                improvement_rate=0.0,
            )

        total_q = sum(
            attempt.total_questions or len(attempt.answers)
            for attempt in attempts
        )
        total_correct = sum(attempt.correct_count for attempt in attempts)
        overall_accuracy = (total_correct / total_q * 100.0) if total_q > 0 else 0.0
        overall_avg = sum(a.percentage for a in attempts) / total_attempts

        # Strongest / weakest subject
        strongest = None
        weakest = None
        if subject_perf:
            strongest = max(subject_perf, key=lambda x: x.average_score)
            weakest = min(subject_perf, key=lambda x: x.average_score)

        # Streaks (consecutive passes)
        current_streak = 0
        longest_streak = 0
        temp_streak = 0
        for attempt in reversed(attempts):  # chronological order for current streak
            if attempt.passed == "yes":
                temp_streak += 1
                if temp_streak > longest_streak:
                    longest_streak = temp_streak
            else:
                temp_streak = 0
        # Current streak is from most recent attempt going backwards
        for attempt in attempts:  # most recent first
            if attempt.passed == "yes":
                current_streak += 1
            else:
                break

        # Improvement rate: compare first half vs second half of attempts
        improvement_rate = 0.0
        if total_attempts >= 4:
            mid = total_attempts // 2
            first_half = [a for a in attempts[mid:]] if mid > 0 else []
            second_half = [a for a in attempts[:mid]]
            if first_half and second_half:
                first_avg = sum(a.percentage for a in first_half) / len(first_half)
                second_avg = sum(a.percentage for a in second_half) / len(second_half)
                improvement_rate = round(second_avg - first_avg, 2)

        quizzes_set = len(set(str(a.quiz_id) for a in attempts))

        return SkillGapAnalysis(
            overall_average=round(overall_avg, 2),
            strongest_subject=strongest.subject if strongest else None,
            weakest_subject=weakest.subject if weakest else None,
            total_quizzes_taken=quizzes_set,
            total_attempts=total_attempts,
            total_questions_answered=total_q,
            overall_accuracy=round(overall_accuracy, 2),
            streak=current_streak,
            longest_streak=longest_streak,
            improvement_rate=improvement_rate,
        )

    def _generate_suggestion(
        self, topic_title: str, subject: str, mistake_rate: float
    ) -> str:
        """Generate AI-style learning suggestions for weak topics."""
        if mistake_rate >= 80:
            return (
                f"🔴 Critical: '{topic_title}' ({subject}) — "
                f"Xatolik darajasi {mistake_rate:.0f}%. "
                f"AI ustoz bilan ushbu mavzuni qayta o'rganishni tavsiya qilamiz."
            )
        elif mistake_rate >= 60:
            return (
                f"🟡 Muhim: '{topic_title}' ({subject}) — "
                f"Xatolik {mistake_rate:.0f}%. "
                f"Asosiy tushunchalarni mustahkamlash uchun testlarni takrorlang."
            )
        else:
            return (
                f"🔵 Yaxshilash mumkin: '{topic_title}' ({subject}) — "
                f"Xatolik {mistake_rate:.0f}%. "
                f"Amaliy misollar yechish orqali ko'nikmalaringizni oshiring."
            )

    def _empty_response(self) -> StudentAnalyticsResponse:
        """Return an empty dashboard when no data exists."""
        return StudentAnalyticsResponse(
            skill_gap=SkillGapAnalysis(
                overall_average=0.0,
                strongest_subject=None,
                weakest_subject=None,
                total_quizzes_taken=0,
                total_attempts=0,
                total_questions_answered=0,
                overall_accuracy=0.0,
                streak=0,
                longest_streak=0,
                improvement_rate=0.0,
            ),
            subject_performance=[],
            weak_topics=[],
            strong_topics=[],
            daily_progress=[],
            performance_timeline=[],
            recent_attempts=[],
            total_time_spent_minutes=0,
        )