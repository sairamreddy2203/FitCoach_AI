"""Agent Orchestrator - Coordinates multi-agent workout generation pipeline."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

import structlog

from fitcoach.agents.base_agent import AgentContext, AgentResponse
from fitcoach.agents.workout_agent import WorkoutAgent
from fitcoach.agents.safety_agent import SafetyAgent
from fitcoach.agents.recovery_agent import RecoveryAgent
from fitcoach.agents.progress_agent import ProgressAgent
from fitcoach.database.user_repository import UserRepository
from fitcoach.database.workout_repository import WorkoutRepository
from fitcoach.models.user import UserProfile
from fitcoach.models.workout import Workout, WorkoutGenerationRequest
from fitcoach.models.feedback import WorkoutFeedback

logger = structlog.get_logger(__name__)


@dataclass
class OrchestrationResult:
    """Result of the orchestration pipeline."""

    success: bool
    workout: Optional[Workout] = None
    safety_result: Optional[dict] = None
    recovery_recommendation: Optional[dict] = None
    progress_analysis: Optional[dict] = None
    errors: list = field(default_factory=list)
    warnings: list = field(default_factory=list)
    processing_time_ms: float = 0.0
    agent_timings: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "success": self.success,
            "workout": self.workout.model_dump() if self.workout else None,
            "safety_result": self.safety_result,
            "recovery_recommendation": self.recovery_recommendation,
            "progress_analysis": self.progress_analysis,
            "errors": self.errors,
            "warnings": self.warnings,
            "processing_time_ms": self.processing_time_ms,
            "agent_timings": self.agent_timings,
        }


class AgentOrchestrator:
    """Orchestrates the multi-agent workout generation pipeline.

    Pipeline flow:
    1. Progress Agent - Analyzes training history
    2. Recovery Agent - Checks if rest is needed
    3. Workout Agent - Generates the workout plan
    4. Safety Agent - Validates safety (always runs last)
    """

    def __init__(
        self,
        user_repo: Optional[UserRepository] = None,
        workout_repo: Optional[WorkoutRepository] = None,
    ):
        # Initialize agents
        self.progress_agent = ProgressAgent()
        self.recovery_agent = RecoveryAgent()
        self.workout_agent = WorkoutAgent()
        self.safety_agent = SafetyAgent()

        # Repositories (can be injected for testing)
        self.user_repo = user_repo
        self.workout_repo = workout_repo

        self.logger = structlog.get_logger("orchestrator")

    def _ensure_repos(self):
        """Lazily initialize repositories if not provided."""
        if self.user_repo is None:
            self.user_repo = UserRepository()
        if self.workout_repo is None:
            self.workout_repo = WorkoutRepository()

    def generate_workout(
        self,
        user: UserProfile,
        request: Optional[WorkoutGenerationRequest] = None,
        skip_progress_analysis: bool = False,
        skip_recovery_check: bool = False,
    ) -> OrchestrationResult:
        """Generate a personalized workout through the agent pipeline.

        Args:
            user: User profile with fitness data and preferences
            request: Optional specific workout request
            skip_progress_analysis: Skip progress agent (faster, less context)
            skip_recovery_check: Skip recovery agent

        Returns:
            OrchestrationResult with workout and all agent outputs
        """
        start_time = datetime.utcnow()
        result = OrchestrationResult(success=False)
        self._ensure_repos()

        try:
            # Create shared context
            context = AgentContext(
                user_profile=user,
                request_type="generate",
            )

            # Get historical data
            recent_workouts = self.workout_repo.get_recent_workouts(
                user.id, days=30, limit=20
            )
            recent_feedback = self.workout_repo.get_recent_feedback(
                user.id, days=30, limit=10
            )
            days_since_rest = self.workout_repo.get_days_since_rest(user.id)

            self.logger.info(
                "Starting workout generation pipeline",
                user_id=user.id,
                recent_workouts=len(recent_workouts),
                days_since_rest=days_since_rest,
            )

            # Step 1: Progress Analysis (optional)
            if not skip_progress_analysis and len(recent_workouts) >= 3:
                progress_start = datetime.utcnow()
                progress_response = self.progress_agent.process(
                    context,
                    workout_history=recent_workouts,
                    feedback_history=recent_feedback,
                )
                result.agent_timings["progress_agent"] = (
                    datetime.utcnow() - progress_start
                ).total_seconds() * 1000

                if progress_response.success:
                    result.progress_analysis = progress_response.data
                    context.add_output("progress_agent", progress_response.data)
                else:
                    result.warnings.append("Progress analysis unavailable")

            # Step 2: Recovery Check (optional but recommended)
            if not skip_recovery_check:
                recovery_start = datetime.utcnow()
                recovery_response = self.recovery_agent.process(
                    context,
                    recent_workouts=recent_workouts,
                    recent_feedback=recent_feedback,
                    days_since_rest=days_since_rest,
                )
                result.agent_timings["recovery_agent"] = (
                    datetime.utcnow() - recovery_start
                ).total_seconds() * 1000

                if recovery_response.success:
                    result.recovery_recommendation = recovery_response.data
                    context.add_output("recovery_agent", recovery_response.data)

                    # Check if full rest is recommended
                    if recovery_response.data.get("needs_rest"):
                        rec_type = recovery_response.data.get("recommendation_type")
                        if rec_type == "full_rest":
                            result.warnings.append(
                                "Rest day recommended - generating light recovery workout"
                            )

            # Step 3: Workout Generation
            workout_start = datetime.utcnow()
            workout_response = self.workout_agent.process(
                context,
                workout_type=request.workout_type.value if request and request.workout_type else None,
                user_request=request.specific_request if request else None,
                energy_level=request.energy_level if request else 7,
                available_time=request.available_time_minutes if request else None,
            )
            result.agent_timings["workout_agent"] = (
                datetime.utcnow() - workout_start
            ).total_seconds() * 1000

            if not workout_response.success:
                result.errors.extend(workout_response.errors)
                return result

            workout = workout_response.data
            context.add_output("workout_agent", workout)

            # Step 4: Safety Validation (ALWAYS runs)
            safety_start = datetime.utcnow()
            safety_response = self.safety_agent.process(
                context,
                workout=workout,
                days_since_rest=days_since_rest,
            )
            result.agent_timings["safety_agent"] = (
                datetime.utcnow() - safety_start
            ).total_seconds() * 1000

            if safety_response.success:
                safety_data = safety_response.data
                result.safety_result = safety_data.get("validation_result")

                # Use the modified workout if safety made changes
                final_workout = safety_data.get("modified_workout", workout)
                result.workout = final_workout

                # Add safety warnings to result
                if result.safety_result:
                    for warning in result.safety_result.get("warnings", []):
                        if warning.get("severity") in ["high", "critical"]:
                            result.warnings.append(warning.get("issue"))
            else:
                # Safety validation failed - still return workout but flag it
                result.workout = workout
                result.warnings.append("Safety validation failed - proceed with caution")

            result.success = True

        except Exception as e:
            self.logger.error("Orchestration failed", error=str(e))
            result.errors.append(str(e))

        result.processing_time_ms = (
            datetime.utcnow() - start_time
        ).total_seconds() * 1000

        self.logger.info(
            "Workout generation completed",
            success=result.success,
            total_time_ms=result.processing_time_ms,
            warnings=len(result.warnings),
        )

        return result

    def quick_generate(
        self,
        user: UserProfile,
        workout_type: Optional[str] = None,
    ) -> OrchestrationResult:
        """Quick workout generation skipping optional agents.

        Faster but less personalized - skips progress and recovery analysis.
        """
        return self.generate_workout(
            user=user,
            request=WorkoutGenerationRequest(
                user_id=user.id,
                workout_type=workout_type,
            ) if workout_type else None,
            skip_progress_analysis=True,
            skip_recovery_check=True,
        )

    def log_feedback(
        self,
        user_id: str,
        workout_id: str,
        feedback: WorkoutFeedback,
    ) -> bool:
        """Log workout feedback."""
        self._ensure_repos()
        try:
            feedback.user_id = user_id
            feedback.workout_id = workout_id
            self.workout_repo.create_feedback(feedback)

            # Update workout status if needed
            if feedback.completed_all_exercises:
                self.workout_repo.complete_workout(
                    user_id,
                    workout_id,
                    actual_duration_minutes=None,  # Could be provided in feedback
                )

            return True
        except Exception as e:
            self.logger.error("Failed to log feedback", error=str(e))
            return False

    def save_workout(
        self,
        workout: Workout,
    ) -> Optional[str]:
        """Save generated workout to database."""
        self._ensure_repos()
        try:
            return self.workout_repo.create_workout(workout)
        except Exception as e:
            self.logger.error("Failed to save workout", error=str(e))
            return None

    def get_progress_summary(
        self,
        user: UserProfile,
        days: int = 7,
    ) -> dict:
        """Get a progress summary for the user."""
        self._ensure_repos()
        try:
            recent_workouts = self.workout_repo.get_recent_workouts(
                user.id, days=days, limit=20
            )
            recent_feedback = self.workout_repo.get_recent_feedback(
                user.id, days=days, limit=10
            )

            context = AgentContext(user_profile=user, request_type="analyze")

            return self.progress_agent.get_weekly_summary(
                context, recent_workouts, recent_feedback
            )
        except Exception as e:
            self.logger.error("Failed to get progress summary", error=str(e))
            return {}

    def get_recovery_status(
        self,
        user: UserProfile,
    ) -> dict:
        """Quick check of user's recovery status."""
        self._ensure_repos()
        try:
            recent_workouts = self.workout_repo.get_recent_workouts(
                user.id, days=14, limit=14
            )
            recent_feedback = self.workout_repo.get_recent_feedback(
                user.id, days=14, limit=7
            )
            days_since_rest = self.workout_repo.get_days_since_rest(user.id)

            context = AgentContext(user_profile=user, request_type="analyze")

            response = self.recovery_agent.process(
                context,
                recent_workouts=recent_workouts,
                recent_feedback=recent_feedback,
                days_since_rest=days_since_rest,
                skip_llm=True,  # Quick rule-based check only
            )

            if response.success:
                return response.data
            return {"needs_rest": False, "recommendation_type": "normal_training"}

        except Exception as e:
            self.logger.error("Failed to get recovery status", error=str(e))
            return {"needs_rest": False, "recommendation_type": "unknown"}
