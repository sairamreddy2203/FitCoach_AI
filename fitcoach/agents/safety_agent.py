"""Safety Agent - Validates workout safety and flags risks."""

from datetime import datetime
from typing import Optional

import structlog

from fitcoach.agents.base_agent import BaseAgent, AgentContext, AgentResponse
from fitcoach.config.prompts.safety_agent import (
    SAFETY_AGENT_SYSTEM_PROMPT,
    SAFETY_CHECK_REQUEST,
)
from fitcoach.core.safety_filters import run_all_safety_filters, SafetyFilterResult
from fitcoach.models.workout import (
    Workout,
    SafetyWarning,
    SafetyWarningSeverity,
)

logger = structlog.get_logger(__name__)


class SafetyValidationResult:
    """Combined result from rule-based and LLM safety checks."""

    def __init__(self):
        self.is_safe = True
        self.confidence_score = 1.0
        self.warnings: list[SafetyWarning] = []
        self.modifications: list[dict] = []
        self.self_check_prompts: list[str] = []
        self.rule_based_passed = True
        self.llm_validation_passed = True

    def merge_filter_result(self, filter_result: SafetyFilterResult):
        """Merge rule-based filter results."""
        self.rule_based_passed = filter_result.passed
        if not filter_result.passed:
            self.is_safe = False

        self.warnings.extend(filter_result.warnings)
        self.modifications.extend(filter_result.modifications)

    def merge_llm_result(self, llm_result: dict):
        """Merge LLM validation results."""
        self.llm_validation_passed = llm_result.get("is_safe", True)
        if not self.llm_validation_passed:
            self.is_safe = False

        # Update confidence (take average of rule-based 1.0 and LLM confidence)
        llm_confidence = llm_result.get("confidence_score", 0.9)
        rule_confidence = 1.0 if self.rule_based_passed else 0.5
        self.confidence_score = (rule_confidence + llm_confidence) / 2

        # Add LLM warnings
        for warning in llm_result.get("warnings", []):
            # Avoid duplicates
            existing_issues = {w.issue for w in self.warnings}
            if warning.get("issue") not in existing_issues:
                self.warnings.append(SafetyWarning(
                    severity=SafetyWarningSeverity(warning.get("severity", "low")),
                    exercise=warning.get("exercise"),
                    issue=warning["issue"],
                    recommendation=warning.get("recommendation", ""),
                ))

        # Add LLM modifications
        for mod in llm_result.get("modifications", []):
            existing_mods = {m["original_exercise"] for m in self.modifications}
            if mod.get("original_exercise") not in existing_mods:
                self.modifications.append(mod)

        # Add self-check prompts
        self.self_check_prompts.extend(llm_result.get("self_check_prompts", []))

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "is_safe": self.is_safe,
            "confidence_score": self.confidence_score,
            "warnings": [
                {
                    "severity": w.severity.value,
                    "exercise": w.exercise,
                    "issue": w.issue,
                    "recommendation": w.recommendation,
                }
                for w in self.warnings
            ],
            "modifications": self.modifications,
            "self_check_prompts": self.self_check_prompts,
            "rule_based_passed": self.rule_based_passed,
            "llm_validation_passed": self.llm_validation_passed,
        }


class SafetyAgent(BaseAgent):
    """Agent responsible for validating workout safety."""

    def __init__(self, **kwargs):
        super().__init__(name="safety_agent", **kwargs)

    def get_system_prompt(self, context: AgentContext) -> str:
        """Generate system prompt with user context."""
        user = context.user_profile

        # Get the workout to validate from context
        workout_output = context.get_output("workout_agent")
        workout_json = "{}"
        if workout_output and isinstance(workout_output, Workout):
            workout_json = workout_output.model_dump_json(indent=2)

        return SAFETY_AGENT_SYSTEM_PROMPT.format(
            age=user.fitness_data.age,
            fitness_level=user.fitness_data.fitness_level.value,
            injuries=self._format_injuries_list(user),
            medical_conditions=", ".join(user.fitness_data.medical_conditions) or "None",
            workout_json=workout_json,
        )

    def get_user_prompt(self, context: AgentContext, **kwargs) -> str:
        """Generate user prompt for safety check."""
        return SAFETY_CHECK_REQUEST

    def process(
        self,
        context: AgentContext,
        workout: Optional[Workout] = None,
        days_since_rest: int = 0,
        skip_llm_validation: bool = False,
        **kwargs,
    ) -> AgentResponse:
        """Validate workout safety using rule-based and LLM checks."""
        start_time = datetime.utcnow()

        # Get workout from context if not provided
        if workout is None:
            workout_output = context.get_output("workout_agent")
            if isinstance(workout_output, Workout):
                workout = workout_output
            else:
                return self._create_error_response(["No workout to validate"])

        try:
            result = SafetyValidationResult()

            # Step 1: Run rule-based safety filters
            self.logger.info("Running rule-based safety filters")
            filter_result = run_all_safety_filters(
                context.user_profile,
                workout,
                days_since_rest=days_since_rest,
            )
            result.merge_filter_result(filter_result)

            # Step 2: Run LLM-based safety check (if not skipped)
            if not skip_llm_validation:
                self.logger.info("Running LLM safety validation")

                # Update context with workout for prompt
                context.add_output("workout_agent", workout)

                user_prompt = self.get_user_prompt(context)
                llm_result = self._call_llm(context, user_prompt)
                result.merge_llm_result(llm_result)

            # Step 3: Apply modifications to workout if needed
            modified_workout = self._apply_safety_modifications(workout, result)

            elapsed = (datetime.utcnow() - start_time).total_seconds() * 1000

            self.logger.info(
                "Safety validation completed",
                is_safe=result.is_safe,
                warnings_count=len(result.warnings),
                modifications_count=len(result.modifications),
                confidence=result.confidence_score,
            )

            return self._create_success_response(
                data={
                    "validation_result": result.to_dict(),
                    "modified_workout": modified_workout,
                },
                confidence=result.confidence_score,
                warnings=[w.issue for w in result.warnings if w.severity in [
                    SafetyWarningSeverity.HIGH,
                    SafetyWarningSeverity.CRITICAL,
                ]],
                processing_time_ms=elapsed,
            )

        except Exception as e:
            self.logger.error("Safety validation failed", error=str(e))
            return self._create_error_response([str(e)])

    def _apply_safety_modifications(
        self,
        workout: Workout,
        result: SafetyValidationResult,
    ) -> Workout:
        """Apply safety modifications to the workout."""
        if not result.modifications:
            # Just add warnings to workout
            workout.safety_warnings = result.warnings
            workout.confidence_score = result.confidence_score
            return workout

        # Create a copy and apply modifications
        modified_exercises = []
        for exercise in workout.main_workout:
            # Check if this exercise needs modification
            modification = None
            for mod in result.modifications:
                if mod["original_exercise"].lower() in exercise.name.lower():
                    modification = mod
                    break

            if modification:
                # Create modified exercise
                modified_exercise = exercise.model_copy()
                modified_exercise.name = modification["suggested_exercise"]
                modified_exercise.modification_if_needed = (
                    f"Modified from {modification['original_exercise']}: "
                    f"{modification['reason']}"
                )
                modified_exercises.append(modified_exercise)
            else:
                modified_exercises.append(exercise)

        workout.main_workout = modified_exercises
        workout.safety_warnings = result.warnings
        workout.confidence_score = result.confidence_score

        return workout

    def quick_validate(
        self,
        user,
        workout: Workout,
        days_since_rest: int = 0,
    ) -> SafetyFilterResult:
        """Quick rule-based only validation (no LLM call)."""
        return run_all_safety_filters(user, workout, days_since_rest)
