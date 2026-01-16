"""Rule-based safety filters for workout validation."""

from typing import Optional

import structlog

from fitcoach.config.constants import (
    INJURY_EXERCISE_RESTRICTIONS,
    MAX_RPE_BY_LEVEL,
    WEEKLY_VOLUME_LIMITS,
    MAX_CONSECUTIVE_TRAINING_DAYS,
    AGE_INTENSITY_MODIFIERS,
)
from fitcoach.models.user import UserProfile, FitnessLevel, InjurySeverity
from fitcoach.models.workout import (
    Workout,
    Exercise,
    SafetyWarning,
    SafetyWarningSeverity,
)

logger = structlog.get_logger(__name__)


class SafetyFilterResult:
    """Result of safety filter check."""

    def __init__(self):
        self.passed = True
        self.warnings: list[SafetyWarning] = []
        self.modifications: list[dict] = []
        self.blocked_exercises: list[str] = []

    def add_warning(
        self,
        severity: SafetyWarningSeverity,
        issue: str,
        recommendation: str,
        exercise: Optional[str] = None,
    ):
        """Add a safety warning."""
        self.warnings.append(
            SafetyWarning(
                severity=severity,
                exercise=exercise,
                issue=issue,
                recommendation=recommendation,
            )
        )
        if severity == SafetyWarningSeverity.CRITICAL:
            self.passed = False

    def add_modification(
        self,
        original_exercise: str,
        suggested_exercise: str,
        reason: str,
    ):
        """Add a modification suggestion."""
        self.modifications.append({
            "original_exercise": original_exercise,
            "suggested_exercise": suggested_exercise,
            "reason": reason,
        })

    def block_exercise(self, exercise_name: str):
        """Block an exercise from being included."""
        self.blocked_exercises.append(exercise_name)

    @property
    def has_warnings(self) -> bool:
        """Check if any warnings exist."""
        return len(self.warnings) > 0

    @property
    def has_critical_warnings(self) -> bool:
        """Check for critical warnings."""
        return any(w.severity == SafetyWarningSeverity.CRITICAL for w in self.warnings)


def normalize_exercise_name(name: str) -> str:
    """Normalize exercise name for comparison."""
    return name.lower().strip().replace(" ", "_").replace("-", "_")


def check_injury_restrictions(
    user: UserProfile,
    workout: Workout,
) -> SafetyFilterResult:
    """Check for exercises that conflict with user injuries."""
    result = SafetyFilterResult()

    for injury in user.fitness_data.injuries:
        body_part = injury.body_part.lower()
        restricted_exercises = INJURY_EXERCISE_RESTRICTIONS.get(body_part, [])

        for exercise in workout.main_workout:
            normalized_name = normalize_exercise_name(exercise.name)

            for restricted in restricted_exercises:
                if restricted in normalized_name or normalized_name in restricted:
                    severity = (
                        SafetyWarningSeverity.CRITICAL
                        if injury.severity == InjurySeverity.SEVERE
                        else SafetyWarningSeverity.HIGH
                        if injury.severity == InjurySeverity.MODERATE
                        else SafetyWarningSeverity.MEDIUM
                    )

                    result.add_warning(
                        severity=severity,
                        issue=f"Exercise '{exercise.name}' may aggravate {body_part} injury",
                        recommendation=f"Consider replacing with a {body_part}-friendly alternative",
                        exercise=exercise.name,
                    )

                    if severity == SafetyWarningSeverity.CRITICAL:
                        result.block_exercise(exercise.name)

    return result


def check_volume_limits(
    user: UserProfile,
    workout: Workout,
) -> SafetyFilterResult:
    """Check if workout volume is within safe limits."""
    result = SafetyFilterResult()
    fitness_level = user.fitness_data.fitness_level
    limits = WEEKLY_VOLUME_LIMITS.get(fitness_level, WEEKLY_VOLUME_LIMITS[FitnessLevel.BEGINNER])

    total_sets = workout.total_sets

    # Single session limits (roughly 1/3 of weekly max for 3-day programs)
    session_max_sets = limits["max"] // 2  # Allow up to half weekly volume in one session

    if total_sets > session_max_sets:
        result.add_warning(
            severity=SafetyWarningSeverity.MEDIUM,
            issue=f"Workout has {total_sets} sets, which is high for {fitness_level.value} level",
            recommendation=f"Consider reducing to {session_max_sets} sets or fewer",
        )

    # Check per-exercise sets
    for exercise in workout.main_workout:
        if exercise.sets > 5 and fitness_level == FitnessLevel.BEGINNER:
            result.add_warning(
                severity=SafetyWarningSeverity.LOW,
                issue=f"{exercise.name} has {exercise.sets} sets",
                recommendation="Beginners typically benefit from 3-4 sets per exercise",
                exercise=exercise.name,
            )

    return result


def check_intensity_limits(
    user: UserProfile,
    workout: Workout,
) -> SafetyFilterResult:
    """Check if workout intensity is appropriate."""
    result = SafetyFilterResult()
    fitness_level = user.fitness_data.fitness_level
    max_rpe = MAX_RPE_BY_LEVEL.get(fitness_level, 7)

    # Check for high-intensity indicators in workout
    high_intensity_keywords = ["max", "heavy", "rpe 9", "rpe 10", "failure", "1rm", "pr attempt"]

    workout_text = (workout.coach_notes or "").lower()
    for exercise in workout.main_workout:
        exercise_text = f"{exercise.name} {exercise.weight_suggestion or ''}".lower()
        workout_text += f" {exercise_text}"

    for keyword in high_intensity_keywords:
        if keyword in workout_text:
            if fitness_level == FitnessLevel.BEGINNER:
                result.add_warning(
                    severity=SafetyWarningSeverity.HIGH,
                    issue=f"High-intensity indicator '{keyword}' found",
                    recommendation=f"Beginners should train at RPE {max_rpe} or below",
                )
            elif fitness_level == FitnessLevel.INTERMEDIATE:
                result.add_warning(
                    severity=SafetyWarningSeverity.LOW,
                    issue=f"High-intensity indicator '{keyword}' found",
                    recommendation="Ensure proper warm-up and consider a spotter",
                )

    return result


def check_age_appropriateness(
    user: UserProfile,
    workout: Workout,
) -> SafetyFilterResult:
    """Check age-specific safety considerations."""
    result = SafetyFilterResult()
    age = user.fitness_data.age

    if age >= 60:
        # Check for high-impact exercises
        high_impact = ["jump", "plyometric", "box jump", "burpee", "sprint"]
        for exercise in workout.main_workout:
            normalized = normalize_exercise_name(exercise.name)
            for impact in high_impact:
                if impact in normalized:
                    result.add_warning(
                        severity=SafetyWarningSeverity.MEDIUM,
                        issue=f"High-impact exercise '{exercise.name}' may not be suitable for age 60+",
                        recommendation="Consider lower-impact alternatives",
                        exercise=exercise.name,
                    )
                    result.add_modification(
                        original_exercise=exercise.name,
                        suggested_exercise=f"Low-impact {exercise.name.replace('Jump', 'Step')}",
                        reason="Reduced joint stress for age 60+",
                    )

        # Check warmup duration
        warmup_duration = sum(w.duration_seconds for w in workout.warmup)
        if warmup_duration < 300:  # Less than 5 minutes
            result.add_warning(
                severity=SafetyWarningSeverity.LOW,
                issue="Warmup duration may be insufficient for age 60+",
                recommendation="Consider extending warmup to 8-10 minutes",
            )

    elif age >= 50:
        # Moderate cautions
        warmup_duration = sum(w.duration_seconds for w in workout.warmup)
        if warmup_duration < 180:  # Less than 3 minutes
            result.add_warning(
                severity=SafetyWarningSeverity.LOW,
                issue="Consider a longer warmup for optimal preparation",
                recommendation="5-7 minute warmup recommended for age 50+",
            )

    return result


def check_rest_periods(
    user: UserProfile,
    workout: Workout,
    days_since_rest: int,
) -> SafetyFilterResult:
    """Check if user needs rest based on training frequency."""
    result = SafetyFilterResult()
    fitness_level = user.fitness_data.fitness_level
    max_consecutive = MAX_CONSECUTIVE_TRAINING_DAYS.get(fitness_level, 4)

    if days_since_rest >= max_consecutive:
        severity = (
            SafetyWarningSeverity.HIGH
            if days_since_rest >= max_consecutive + 2
            else SafetyWarningSeverity.MEDIUM
        )
        result.add_warning(
            severity=severity,
            issue=f"{days_since_rest} consecutive training days detected",
            recommendation="Consider taking a rest day for optimal recovery",
        )

    return result


def check_exercise_complexity(
    user: UserProfile,
    workout: Workout,
) -> SafetyFilterResult:
    """Check if exercises are appropriate for user's experience level."""
    result = SafetyFilterResult()

    advanced_exercises = [
        "snatch", "clean", "jerk", "muscle_up", "pistol_squat",
        "handstand", "front_lever", "back_lever", "planche",
    ]

    if user.fitness_data.fitness_level == FitnessLevel.BEGINNER:
        for exercise in workout.main_workout:
            normalized = normalize_exercise_name(exercise.name)
            for advanced in advanced_exercises:
                if advanced in normalized:
                    result.add_warning(
                        severity=SafetyWarningSeverity.HIGH,
                        issue=f"'{exercise.name}' is an advanced movement",
                        recommendation="This exercise requires significant skill. Learn progressions first.",
                        exercise=exercise.name,
                    )
                    break

    return result


def run_all_safety_filters(
    user: UserProfile,
    workout: Workout,
    days_since_rest: int = 0,
) -> SafetyFilterResult:
    """Run all safety filters and aggregate results."""
    combined_result = SafetyFilterResult()

    # Run all filters
    filters = [
        check_injury_restrictions(user, workout),
        check_volume_limits(user, workout),
        check_intensity_limits(user, workout),
        check_age_appropriateness(user, workout),
        check_rest_periods(user, workout, days_since_rest),
        check_exercise_complexity(user, workout),
    ]

    for filter_result in filters:
        combined_result.warnings.extend(filter_result.warnings)
        combined_result.modifications.extend(filter_result.modifications)
        combined_result.blocked_exercises.extend(filter_result.blocked_exercises)
        if not filter_result.passed:
            combined_result.passed = False

    # Sort warnings by severity
    severity_order = {
        SafetyWarningSeverity.CRITICAL: 0,
        SafetyWarningSeverity.HIGH: 1,
        SafetyWarningSeverity.MEDIUM: 2,
        SafetyWarningSeverity.LOW: 3,
    }
    combined_result.warnings.sort(key=lambda w: severity_order[w.severity])

    logger.info(
        "Safety filters completed",
        passed=combined_result.passed,
        warning_count=len(combined_result.warnings),
        blocked_count=len(combined_result.blocked_exercises),
    )

    return combined_result
