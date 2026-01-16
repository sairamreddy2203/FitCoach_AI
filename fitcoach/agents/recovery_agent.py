"""Recovery Agent - Analyzes training load and recommends recovery."""

from datetime import datetime
from typing import Optional

import structlog

from fitcoach.agents.base_agent import BaseAgent, AgentContext, AgentResponse
from fitcoach.config.prompts.recovery_agent import (
    RECOVERY_AGENT_SYSTEM_PROMPT,
    RECOVERY_CHECK_REQUEST,
)
from fitcoach.config.constants import MAX_CONSECUTIVE_TRAINING_DAYS
from fitcoach.models.workout import Workout
from fitcoach.models.feedback import WorkoutFeedback, DifficultyRating

logger = structlog.get_logger(__name__)


class RecoveryRecommendation:
    """Recovery recommendation result."""

    def __init__(self):
        self.needs_rest = False
        self.recommendation_type = "normal_training"
        self.reasoning = ""
        self.max_intensity = "moderate"
        self.volume_reduction = "0%"
        self.focus_areas: list[str] = []
        self.recovery_activities: list[dict] = []
        self.notes = ""

    @classmethod
    def from_dict(cls, data: dict) -> "RecoveryRecommendation":
        """Create from dictionary."""
        rec = cls()
        rec.needs_rest = data.get("needs_rest", False)
        rec.recommendation_type = data.get("recommendation_type", "normal_training")
        rec.reasoning = data.get("reasoning", "")

        training_guidance = data.get("if_training_today", {})
        rec.max_intensity = training_guidance.get("max_intensity", "moderate")
        rec.volume_reduction = training_guidance.get("recommended_volume_reduction", "0%")
        rec.focus_areas = training_guidance.get("focus_areas", [])

        rec.recovery_activities = data.get("recovery_activities", [])
        rec.notes = data.get("notes", "")

        return rec

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "needs_rest": self.needs_rest,
            "recommendation_type": self.recommendation_type,
            "reasoning": self.reasoning,
            "if_training_today": {
                "max_intensity": self.max_intensity,
                "recommended_volume_reduction": self.volume_reduction,
                "focus_areas": self.focus_areas,
            },
            "recovery_activities": self.recovery_activities,
            "notes": self.notes,
        }


class RecoveryAgent(BaseAgent):
    """Agent responsible for analyzing recovery status and needs."""

    def __init__(self, **kwargs):
        super().__init__(name="recovery_agent", **kwargs)

    def get_system_prompt(self, context: AgentContext) -> str:
        """Generate system prompt with recovery context."""
        user = context.user_profile

        # Get training history from metadata
        training_history = context.metadata.get("training_history", [])
        feedback_list = context.metadata.get("feedback_list", [])
        days_since_rest = context.metadata.get("days_since_rest", 0)

        # Format training history
        history_str = self._format_training_history(training_history)
        feedback_str = self._format_feedback_summary(feedback_list)
        soreness_str = self._format_soreness_summary(feedback_list)

        # Calculate average difficulty from recent feedback
        avg_difficulty = "N/A"
        if feedback_list:
            difficulties = [f.difficulty_rating.value for f in feedback_list]
            avg_difficulty = f"{sum(difficulties) / len(difficulties):.1f}/5"

        return RECOVERY_AGENT_SYSTEM_PROMPT.format(
            age=user.fitness_data.age,
            fitness_level=user.fitness_data.fitness_level.value,
            primary_goal=user.fitness_data.primary_goal.value,
            days_per_week=user.preferences.days_per_week,
            training_history=history_str,
            feedback_summary=feedback_str,
            days_since_rest=days_since_rest,
            training_streak=days_since_rest,  # Same as consecutive training days
            avg_difficulty=avg_difficulty,
            soreness_summary=soreness_str,
        )

    def get_user_prompt(self, context: AgentContext, **kwargs) -> str:
        """Generate user prompt for recovery check."""
        return RECOVERY_CHECK_REQUEST

    def process(
        self,
        context: AgentContext,
        recent_workouts: Optional[list[Workout]] = None,
        recent_feedback: Optional[list[WorkoutFeedback]] = None,
        days_since_rest: int = 0,
        skip_llm: bool = False,
        **kwargs,
    ) -> AgentResponse:
        """Analyze recovery status and provide recommendations."""
        start_time = datetime.utcnow()

        # Store data in context metadata for prompt generation
        context.metadata["training_history"] = recent_workouts or []
        context.metadata["feedback_list"] = recent_feedback or []
        context.metadata["days_since_rest"] = days_since_rest

        try:
            # First, do a quick rule-based check
            quick_result = self._quick_recovery_check(
                context.user_profile,
                recent_workouts or [],
                recent_feedback or [],
                days_since_rest,
            )

            # If quick check recommends rest, we might skip LLM
            if quick_result.needs_rest and quick_result.recommendation_type == "full_rest":
                self.logger.info(
                    "Quick check recommends full rest",
                    reason=quick_result.reasoning,
                )
                elapsed = (datetime.utcnow() - start_time).total_seconds() * 1000
                return self._create_success_response(
                    data=quick_result.to_dict(),
                    confidence=0.95,
                    processing_time_ms=elapsed,
                )

            # Get LLM analysis for more nuanced recommendation
            if not skip_llm:
                user_prompt = self.get_user_prompt(context)
                llm_result = self._call_llm(context, user_prompt)
                recommendation = RecoveryRecommendation.from_dict(llm_result)
            else:
                recommendation = quick_result

            elapsed = (datetime.utcnow() - start_time).total_seconds() * 1000

            self.logger.info(
                "Recovery analysis completed",
                needs_rest=recommendation.needs_rest,
                recommendation_type=recommendation.recommendation_type,
            )

            return self._create_success_response(
                data=recommendation.to_dict(),
                confidence=0.9,
                processing_time_ms=elapsed,
            )

        except Exception as e:
            self.logger.error("Recovery analysis failed", error=str(e))
            return self._create_error_response([str(e)])

    def _quick_recovery_check(
        self,
        user,
        recent_workouts: list[Workout],
        recent_feedback: list[WorkoutFeedback],
        days_since_rest: int,
    ) -> RecoveryRecommendation:
        """Quick rule-based recovery check."""
        result = RecoveryRecommendation()
        fitness_level = user.fitness_data.fitness_level
        max_consecutive = MAX_CONSECUTIVE_TRAINING_DAYS.get(fitness_level, 4)

        # Check consecutive training days
        if days_since_rest >= max_consecutive + 1:
            result.needs_rest = True
            result.recommendation_type = "full_rest"
            result.reasoning = (
                f"You've trained {days_since_rest} days in a row. "
                f"Rest is important for {fitness_level.value} level athletes."
            )
            result.recovery_activities = [
                {"activity": "Light stretching", "duration_minutes": 15, "benefit": "Flexibility"},
                {"activity": "Walk", "duration_minutes": 20, "benefit": "Active recovery"},
            ]
            return result

        if days_since_rest >= max_consecutive:
            result.needs_rest = False  # Can train but should be lighter
            result.recommendation_type = "light_session"
            result.reasoning = (
                f"{days_since_rest} consecutive training days. "
                "Consider a lighter session today."
            )
            result.max_intensity = "low"
            result.volume_reduction = "25%"
            return result

        # Check recent feedback for "too hard" patterns
        if recent_feedback:
            recent_hard = sum(
                1 for f in recent_feedback[-3:]  # Last 3 sessions
                if f.difficulty_rating in [DifficultyRating.SLIGHTLY_HARD, DifficultyRating.TOO_HARD]
            )
            if recent_hard >= 2:
                result.recommendation_type = "deload"
                result.reasoning = "Recent sessions rated as difficult. Consider a deload."
                result.max_intensity = "moderate"
                result.volume_reduction = "25%"
                return result

            # Check for declining energy
            if len(recent_feedback) >= 2:
                energy_changes = [f.energy_change for f in recent_feedback[-2:]]
                if all(e < -2 for e in energy_changes):
                    result.recommendation_type = "light_session"
                    result.reasoning = "Energy levels declining post-workout."
                    result.max_intensity = "moderate"
                    return result

        # Default: normal training
        result.recommendation_type = "normal_training"
        result.reasoning = "Recovery indicators look good. Ready for normal training."
        result.max_intensity = "high"
        result.volume_reduction = "0%"

        return result

    def _format_training_history(self, workouts: list[Workout]) -> str:
        """Format workout history for prompt."""
        if not workouts:
            return "No recent workouts recorded."

        lines = []
        for workout in workouts[-7:]:  # Last 7 workouts
            date_str = workout.date.strftime("%Y-%m-%d") if workout.date else "Unknown"
            lines.append(
                f"- {date_str}: {workout.workout_name} "
                f"({workout.focus_area.value}, {workout.total_exercises} exercises, "
                f"{workout.planned_duration_minutes} min)"
            )
        return "\n".join(lines)

    def _format_feedback_summary(self, feedback_list: list[WorkoutFeedback]) -> str:
        """Format feedback summary for prompt."""
        if not feedback_list:
            return "No feedback recorded yet."

        lines = []
        for fb in feedback_list[-5:]:  # Last 5 feedback entries
            difficulty = fb.difficulty_rating.name.replace("_", " ").title()
            lines.append(
                f"- Rating: {fb.overall_rating}/5, Difficulty: {difficulty}, "
                f"Energy change: {fb.energy_change:+d}"
            )
        return "\n".join(lines)

    def _format_soreness_summary(self, feedback_list: list[WorkoutFeedback]) -> str:
        """Format soreness summary from recent feedback."""
        if not feedback_list:
            return "No soreness data available."

        soreness_data = {}
        for fb in feedback_list[-3:]:  # Last 3 entries
            for report in fb.soreness_reports:
                if report.body_part not in soreness_data:
                    soreness_data[report.body_part] = []
                soreness_data[report.body_part].append(report.level.value)

        if not soreness_data:
            return "No significant soreness reported."

        lines = []
        for body_part, levels in soreness_data.items():
            avg_level = sum(levels) / len(levels)
            if avg_level >= 2:
                lines.append(f"- {body_part}: {avg_level:.1f}/5 average soreness")

        return "\n".join(lines) if lines else "Soreness levels normal."
