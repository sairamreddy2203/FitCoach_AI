"""Progress Agent - Analyzes training progress and provides insights."""

from datetime import datetime
from typing import Optional

import structlog

from fitcoach.agents.base_agent import BaseAgent, AgentContext, AgentResponse
from fitcoach.config.prompts.progress_agent import (
    PROGRESS_AGENT_SYSTEM_PROMPT,
    PROGRESS_ANALYSIS_REQUEST,
)
from fitcoach.models.workout import Workout, WorkoutStatus
from fitcoach.models.feedback import WorkoutFeedback

logger = structlog.get_logger(__name__)


class ProgressAnalysis:
    """Progress analysis result."""

    def __init__(self):
        self.overall_progress = "moderate"
        self.adherence_rate = 0.0
        self.key_achievements: list[str] = []
        self.progression_insights: list[dict] = []
        self.muscle_group_balance = {"assessment": "balanced", "notes": ""}
        self.recommendations: list[str] = []
        self.exercises_to_progress: list[str] = []
        self.exercises_to_modify: list[dict] = []
        self.motivational_note = ""

    @classmethod
    def from_dict(cls, data: dict) -> "ProgressAnalysis":
        """Create from dictionary."""
        analysis = cls()
        analysis.overall_progress = data.get("overall_progress", "moderate")
        analysis.adherence_rate = data.get("adherence_rate", 0.0)
        analysis.key_achievements = data.get("key_achievements", [])
        analysis.progression_insights = data.get("progression_insights", [])
        analysis.muscle_group_balance = data.get(
            "muscle_group_balance",
            {"assessment": "balanced", "notes": ""}
        )
        analysis.recommendations = data.get("recommendations_for_next_phase", [])
        analysis.exercises_to_progress = data.get("exercises_to_progress", [])
        analysis.exercises_to_modify = data.get("exercises_to_modify", [])
        analysis.motivational_note = data.get("motivational_note", "")
        return analysis

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "overall_progress": self.overall_progress,
            "adherence_rate": self.adherence_rate,
            "key_achievements": self.key_achievements,
            "progression_insights": self.progression_insights,
            "muscle_group_balance": self.muscle_group_balance,
            "recommendations_for_next_phase": self.recommendations,
            "exercises_to_progress": self.exercises_to_progress,
            "exercises_to_modify": self.exercises_to_modify,
            "motivational_note": self.motivational_note,
        }


class ProgressAgent(BaseAgent):
    """Agent responsible for analyzing training progress."""

    def __init__(self, **kwargs):
        super().__init__(name="progress_agent", **kwargs)

    def get_system_prompt(self, context: AgentContext) -> str:
        """Generate system prompt with progress context."""
        user = context.user_profile

        # Get history from metadata
        workout_history = context.metadata.get("workout_history", [])
        feedback_history = context.metadata.get("feedback_history", [])

        # Format histories
        workout_str = self._format_workout_history(workout_history)
        feedback_str = self._format_feedback_history(feedback_history)

        # Get training start date (from first workout or user creation)
        training_start = "Unknown"
        if workout_history:
            oldest = min(workout_history, key=lambda w: w.date)
            training_start = oldest.date.strftime("%Y-%m-%d")

        return PROGRESS_AGENT_SYSTEM_PROMPT.format(
            primary_goal=user.fitness_data.primary_goal.value,
            secondary_goals=", ".join(g.value for g in user.fitness_data.secondary_goals) or "None",
            fitness_level=user.fitness_data.fitness_level.value,
            training_start_date=training_start,
            workout_history=workout_str,
            feedback_history=feedback_str,
        )

    def get_user_prompt(self, context: AgentContext, **kwargs) -> str:
        """Generate user prompt for progress analysis."""
        return PROGRESS_ANALYSIS_REQUEST

    def process(
        self,
        context: AgentContext,
        workout_history: Optional[list[Workout]] = None,
        feedback_history: Optional[list[WorkoutFeedback]] = None,
        skip_llm: bool = False,
        **kwargs,
    ) -> AgentResponse:
        """Analyze training progress."""
        start_time = datetime.utcnow()

        # Store in context for prompt generation
        context.metadata["workout_history"] = workout_history or []
        context.metadata["feedback_history"] = feedback_history or []

        try:
            # Calculate basic stats first
            stats = self._calculate_progress_stats(
                workout_history or [],
                feedback_history or [],
            )

            # If not enough data, return basic analysis
            if len(workout_history or []) < 3:
                self.logger.info("Insufficient workout history for full analysis")
                analysis = ProgressAnalysis()
                analysis.overall_progress = "insufficient_data"
                analysis.adherence_rate = stats["adherence_rate"]
                analysis.motivational_note = (
                    "Keep going! A few more workouts and we'll have great insights for you."
                )
                elapsed = (datetime.utcnow() - start_time).total_seconds() * 1000
                return self._create_success_response(
                    data=analysis.to_dict(),
                    confidence=0.5,
                    processing_time_ms=elapsed,
                )

            # Get LLM analysis
            if not skip_llm:
                user_prompt = self.get_user_prompt(context)
                llm_result = self._call_llm(context, user_prompt)
                analysis = ProgressAnalysis.from_dict(llm_result)
            else:
                analysis = self._basic_progress_analysis(stats)

            # Merge calculated stats
            analysis.adherence_rate = stats["adherence_rate"]
            if not analysis.key_achievements:
                analysis.key_achievements = stats.get("achievements", [])

            elapsed = (datetime.utcnow() - start_time).total_seconds() * 1000

            self.logger.info(
                "Progress analysis completed",
                overall_progress=analysis.overall_progress,
                adherence_rate=analysis.adherence_rate,
            )

            return self._create_success_response(
                data=analysis.to_dict(),
                confidence=0.85,
                processing_time_ms=elapsed,
            )

        except Exception as e:
            self.logger.error("Progress analysis failed", error=str(e))
            return self._create_error_response([str(e)])

    def _calculate_progress_stats(
        self,
        workouts: list[Workout],
        feedback: list[WorkoutFeedback],
    ) -> dict:
        """Calculate basic progress statistics."""
        stats = {
            "total_workouts": len(workouts),
            "completed_workouts": 0,
            "skipped_workouts": 0,
            "adherence_rate": 0.0,
            "total_duration_minutes": 0,
            "avg_rating": None,
            "avg_difficulty": None,
            "achievements": [],
        }

        if not workouts:
            return stats

        # Count completed/skipped
        stats["completed_workouts"] = sum(
            1 for w in workouts if w.status == WorkoutStatus.COMPLETED
        )
        stats["skipped_workouts"] = sum(
            1 for w in workouts if w.status == WorkoutStatus.SKIPPED
        )

        # Adherence rate
        if stats["total_workouts"] > 0:
            stats["adherence_rate"] = (
                stats["completed_workouts"] / stats["total_workouts"]
            )

        # Total duration
        stats["total_duration_minutes"] = sum(
            w.actual_duration_minutes or w.planned_duration_minutes
            for w in workouts
            if w.status == WorkoutStatus.COMPLETED
        )

        # Feedback stats
        if feedback:
            stats["avg_rating"] = sum(f.overall_rating for f in feedback) / len(feedback)
            stats["avg_difficulty"] = (
                sum(f.difficulty_rating.value for f in feedback) / len(feedback)
            )

        # Generate achievements
        if stats["completed_workouts"] >= 5:
            stats["achievements"].append(f"Completed {stats['completed_workouts']} workouts!")
        if stats["adherence_rate"] >= 0.8:
            stats["achievements"].append(f"Great consistency at {stats['adherence_rate']:.0%}!")
        if stats["total_duration_minutes"] >= 300:
            hours = stats["total_duration_minutes"] / 60
            stats["achievements"].append(f"Logged {hours:.1f} hours of training!")

        return stats

    def _basic_progress_analysis(self, stats: dict) -> ProgressAnalysis:
        """Generate basic analysis from stats without LLM."""
        analysis = ProgressAnalysis()

        # Determine overall progress based on adherence
        adherence = stats["adherence_rate"]
        if adherence >= 0.9:
            analysis.overall_progress = "excellent"
        elif adherence >= 0.75:
            analysis.overall_progress = "good"
        elif adherence >= 0.5:
            analysis.overall_progress = "moderate"
        else:
            analysis.overall_progress = "needs_improvement"

        analysis.adherence_rate = adherence
        analysis.key_achievements = stats.get("achievements", [])

        # Basic recommendations
        if adherence < 0.7:
            analysis.recommendations.append(
                "Focus on consistency - try to hit at least 3 workouts per week"
            )
        if stats.get("avg_difficulty") and stats["avg_difficulty"] > 4:
            analysis.recommendations.append(
                "Workouts seem challenging - consider a deload week"
            )
        if stats.get("avg_difficulty") and stats["avg_difficulty"] < 2.5:
            analysis.recommendations.append(
                "Time to progress! Increase weights or reps on key exercises"
            )

        analysis.motivational_note = "Every workout counts. Keep showing up!"

        return analysis

    def _format_workout_history(self, workouts: list[Workout]) -> str:
        """Format workout history for prompt."""
        if not workouts:
            return "No workout history available."

        lines = []
        for workout in workouts:
            date_str = workout.date.strftime("%Y-%m-%d")
            status = workout.status.value
            exercises = [ex.name for ex in workout.main_workout]
            duration = workout.actual_duration_minutes or workout.planned_duration_minutes

            lines.append(f"""
Date: {date_str}
Name: {workout.workout_name}
Focus: {workout.focus_area.value}
Status: {status}
Duration: {duration} minutes
Exercises: {', '.join(exercises)}
---""")

        return "\n".join(lines)

    def _format_feedback_history(self, feedback: list[WorkoutFeedback]) -> str:
        """Format feedback history for prompt."""
        if not feedback:
            return "No feedback recorded yet."

        lines = []
        for fb in feedback:
            date_str = fb.date.strftime("%Y-%m-%d")
            lines.append(f"""
Date: {date_str}
Rating: {fb.overall_rating}/5
Difficulty: {fb.difficulty_rating.name}
Energy before/after: {fb.energy_before} -> {fb.energy_after}
Would repeat: {'Yes' if fb.would_repeat else 'No'}
Notes: {fb.notes or 'None'}
---""")

        return "\n".join(lines)

    def get_weekly_summary(
        self,
        context: AgentContext,
        workouts: list[Workout],
        feedback: list[WorkoutFeedback],
    ) -> dict:
        """Generate a simple weekly summary."""
        stats = self._calculate_progress_stats(workouts, feedback)

        return {
            "workouts_completed": stats["completed_workouts"],
            "workouts_planned": stats["total_workouts"],
            "adherence_percentage": round(stats["adherence_rate"] * 100),
            "total_training_minutes": stats["total_duration_minutes"],
            "average_satisfaction": round(stats["avg_rating"], 1) if stats["avg_rating"] else None,
            "achievements": stats["achievements"],
        }
