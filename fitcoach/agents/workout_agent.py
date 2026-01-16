"""Workout Agent - Generates personalized workout plans."""

from datetime import datetime
from typing import Optional

import structlog

from fitcoach.agents.base_agent import BaseAgent, AgentContext, AgentResponse
from fitcoach.config.prompts.workout_agent import (
    WORKOUT_AGENT_SYSTEM_PROMPT,
    WORKOUT_REQUEST_TEMPLATE,
)
from fitcoach.models.workout import (
    Workout,
    WorkoutFocus,
    Exercise,
    WarmupExercise,
    CooldownExercise,
    MuscleGroup,
)
from fitcoach.models.user import UserProfile

logger = structlog.get_logger(__name__)


class WorkoutAgent(BaseAgent):
    """Agent responsible for generating personalized workout plans."""

    def __init__(self, **kwargs):
        super().__init__(name="workout_agent", **kwargs)

    def get_system_prompt(self, context: AgentContext) -> str:
        """Generate system prompt with user context."""
        user = context.user_profile

        # Get progress context from previous agents
        progress_context = context.get_output("progress_agent")
        progress_str = "No previous session data available."
        if progress_context:
            progress_str = self._format_progress_context(progress_context)

        # Get recovery context
        recovery_context = context.get_output("recovery_agent")
        recovery_str = "Normal training recommended."
        if recovery_context:
            recovery_str = self._format_recovery_context(recovery_context)

        # Format excluded exercises
        excluded = user.preferences.excluded_exercises or []
        # Add injury-related exclusions
        for injury in user.fitness_data.injuries:
            excluded.append(f"Avoid exercises stressing {injury.body_part}")

        excluded_str = "\n".join(f"- {e}" for e in excluded) if excluded else "None"

        return WORKOUT_AGENT_SYSTEM_PROMPT.format(
            display_name=user.display_name,
            age=user.fitness_data.age,
            weight_kg=user.fitness_data.weight_kg,
            fitness_level=user.fitness_data.fitness_level.value,
            primary_goal=user.fitness_data.primary_goal.value,
            secondary_goals=", ".join(g.value for g in user.fitness_data.secondary_goals) or "None",
            equipment=self._format_equipment_list(user),
            injuries=self._format_injuries_list(user),
            days_per_week=user.preferences.days_per_week,
            session_duration=user.preferences.session_duration_minutes,
            excluded_exercises=excluded_str,
            progress_context=progress_str,
            recovery_context=recovery_str,
        )

    def get_user_prompt(
        self,
        context: AgentContext,
        workout_type: Optional[str] = None,
        user_request: Optional[str] = None,
        energy_level: int = 7,
        available_time: Optional[int] = None,
        focus_preference: Optional[str] = None,
        **kwargs,
    ) -> str:
        """Generate user prompt for workout request."""
        user = context.user_profile

        return WORKOUT_REQUEST_TEMPLATE.format(
            workout_type=workout_type or "balanced",
            user_request=user_request or "Generate a workout matching my goals",
            energy_level=energy_level,
            available_time=available_time or user.preferences.session_duration_minutes,
            focus_preference=focus_preference or user.fitness_data.primary_goal.value,
        )

    def process(
        self,
        context: AgentContext,
        workout_type: Optional[str] = None,
        user_request: Optional[str] = None,
        energy_level: int = 7,
        available_time: Optional[int] = None,
        focus_preference: Optional[str] = None,
        **kwargs,
    ) -> AgentResponse:
        """Generate a workout plan."""
        start_time = datetime.utcnow()

        # Validate input
        is_valid, errors = self.validate_input(context)
        if not is_valid:
            return self._create_error_response(errors)

        try:
            # Check recovery recommendation
            recovery_output = context.get_output("recovery_agent")
            if recovery_output and recovery_output.get("needs_rest"):
                self.logger.info("Rest day recommended, adjusting workout")
                # Could return a rest/mobility workout instead
                if recovery_output.get("recommendation_type") == "full_rest":
                    return self._create_rest_day_response(context)

            # Generate user prompt
            user_prompt = self.get_user_prompt(
                context,
                workout_type=workout_type,
                user_request=user_request,
                energy_level=energy_level,
                available_time=available_time,
                focus_preference=focus_preference,
            )

            # Call LLM
            raw_response = self._call_llm(context, user_prompt)

            # Parse into Workout model
            workout = self._parse_workout_response(
                context.user_profile, raw_response
            )

            elapsed = (datetime.utcnow() - start_time).total_seconds() * 1000

            self.logger.info(
                "Workout generated",
                workout_name=workout.workout_name,
                exercises=len(workout.main_workout),
                duration=workout.planned_duration_minutes,
            )

            return self._create_success_response(
                data=workout,
                confidence=0.9,  # Default confidence, may be adjusted by safety agent
                processing_time_ms=elapsed,
            )

        except Exception as e:
            self.logger.error("Workout generation failed", error=str(e))
            return self._create_error_response([str(e)])

    def _parse_workout_response(
        self,
        user: UserProfile,
        response: dict,
    ) -> Workout:
        """Parse LLM response into Workout model."""
        # Parse focus area
        focus_area_str = response.get("focus_area", "full_body")
        try:
            focus_area = WorkoutFocus(focus_area_str)
        except ValueError:
            focus_area = WorkoutFocus.FULL_BODY

        # Parse warmup exercises
        warmup = []
        for w in response.get("warmup", []):
            warmup.append(WarmupExercise(
                exercise=w.get("exercise", ""),
                duration_seconds=w.get("duration_seconds", 30),
                notes=w.get("notes"),
            ))

        # Parse main workout exercises
        main_workout = []
        for ex in response.get("main_workout", []):
            # Parse muscle groups if provided
            primary_muscles = []
            for muscle in ex.get("primary_muscles", []):
                try:
                    primary_muscles.append(MuscleGroup(muscle))
                except ValueError:
                    pass

            main_workout.append(Exercise(
                name=ex.get("exercise", "Unknown Exercise"),
                sets=ex.get("sets", 3),
                reps=ex.get("reps", 10),
                rest_seconds=ex.get("rest_seconds", 60),
                weight_suggestion=ex.get("weight_suggestion"),
                primary_muscles=primary_muscles,
                form_cues=ex.get("form_cues", [])[:3],  # Limit to 3
                modification_if_needed=ex.get("modification_if_needed"),
            ))

        # Parse cooldown
        cooldown = []
        for c in response.get("cooldown", []):
            cooldown.append(CooldownExercise(
                exercise=c.get("exercise", ""),
                duration_seconds=c.get("duration_seconds", 30),
            ))

        return Workout(
            user_id=user.id or "",
            workout_name=response.get("workout_name", "Custom Workout"),
            focus_area=focus_area,
            planned_duration_minutes=response.get("estimated_duration_minutes", 45),
            warmup=warmup,
            main_workout=main_workout,
            cooldown=cooldown,
            coach_notes=response.get("coach_notes"),
            generated_by_agent=True,
        )

    def _create_rest_day_response(self, context: AgentContext) -> AgentResponse:
        """Create a response recommending rest."""
        user = context.user_profile
        recovery_output = context.get_output("recovery_agent")

        rest_workout = Workout(
            user_id=user.id or "",
            workout_name="Active Recovery Day",
            focus_area=WorkoutFocus.ACTIVE_RECOVERY,
            planned_duration_minutes=20,
            warmup=[],
            main_workout=[],
            cooldown=[
                CooldownExercise(exercise="Light stretching", duration_seconds=300),
                CooldownExercise(exercise="Deep breathing", duration_seconds=180),
            ],
            coach_notes="Rest day recommended. Focus on recovery activities.",
            generated_by_agent=True,
        )

        return self._create_success_response(
            data=rest_workout,
            confidence=1.0,
            warnings=["Rest day recommended based on recent training load"],
        )

    def _format_progress_context(self, progress_output: dict) -> str:
        """Format progress agent output for prompt."""
        lines = []
        lines.append(f"Overall progress: {progress_output.get('overall_progress', 'unknown')}")
        lines.append(f"Adherence rate: {progress_output.get('adherence_rate', 0):.0%}")

        insights = progress_output.get("progression_insights", [])
        if insights:
            lines.append("\nExercise trends:")
            for insight in insights[:3]:  # Limit to 3
                lines.append(f"- {insight.get('exercise')}: {insight.get('trend')}")

        recs = progress_output.get("recommendations_for_next_phase", [])
        if recs:
            lines.append("\nRecommendations:")
            for rec in recs[:2]:
                lines.append(f"- {rec}")

        return "\n".join(lines)

    def _format_recovery_context(self, recovery_output: dict) -> str:
        """Format recovery agent output for prompt."""
        lines = []
        rec_type = recovery_output.get("recommendation_type", "normal_training")
        lines.append(f"Recommendation: {rec_type}")

        if recovery_output.get("needs_rest"):
            lines.append("Note: Rest day recommended")
        else:
            training_guidance = recovery_output.get("if_training_today", {})
            max_intensity = training_guidance.get("max_intensity", "moderate")
            volume_reduction = training_guidance.get("recommended_volume_reduction", "0%")
            lines.append(f"Max intensity: {max_intensity}")
            lines.append(f"Volume adjustment: {volume_reduction}")

        return "\n".join(lines)
