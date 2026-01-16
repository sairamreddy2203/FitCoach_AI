"""Workout-related Pydantic models."""

from datetime import datetime
from enum import Enum
from typing import Optional, Union

from pydantic import BaseModel, Field, field_validator


class WorkoutStatus(str, Enum):
    """Workout completion status."""

    PLANNED = "planned"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    SKIPPED = "skipped"


class WorkoutFocus(str, Enum):
    """Workout focus areas."""

    FULL_BODY = "full_body"
    UPPER_BODY = "upper_body"
    LOWER_BODY = "lower_body"
    PUSH = "push"
    PULL = "pull"
    LEGS = "legs"
    CORE = "core"
    CARDIO = "cardio"
    MOBILITY = "mobility"
    ACTIVE_RECOVERY = "active_recovery"


class MuscleGroup(str, Enum):
    """Major muscle groups."""

    CHEST = "chest"
    BACK = "back"
    SHOULDERS = "shoulders"
    BICEPS = "biceps"
    TRICEPS = "triceps"
    FOREARMS = "forearms"
    QUADRICEPS = "quadriceps"
    HAMSTRINGS = "hamstrings"
    GLUTES = "glutes"
    CALVES = "calves"
    CORE = "core"
    FULL_BODY = "full_body"


class SafetyWarningSeverity(str, Enum):
    """Safety warning severity levels."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class SafetyWarning(BaseModel):
    """Safety warning for a workout or exercise."""

    severity: SafetyWarningSeverity
    exercise: Optional[str] = Field(default=None, description="Specific exercise if applicable")
    issue: str = Field(..., description="Description of the safety concern")
    recommendation: str = Field(..., description="Suggested action or modification")


class WarmupExercise(BaseModel):
    """Warmup exercise definition."""

    exercise: str
    duration_seconds: int = Field(ge=10, le=300)
    notes: Optional[str] = None


class CooldownExercise(BaseModel):
    """Cooldown/stretching exercise definition."""

    exercise: str
    duration_seconds: int = Field(ge=10, le=300)
    notes: Optional[str] = None


class WorkoutSet(BaseModel):
    """Individual set within an exercise."""

    set_number: int = Field(ge=1)
    reps_planned: Union[int, str] = Field(..., description="Target reps or range like '8-12'")
    reps_actual: Optional[int] = Field(default=None, description="Actual reps completed")
    weight_kg: Optional[float] = Field(default=None, ge=0, description="Weight used")
    rpe: Optional[int] = Field(default=None, ge=1, le=10, description="Rate of Perceived Exertion")
    notes: Optional[str] = None


class Exercise(BaseModel):
    """Exercise within a workout."""

    name: str = Field(..., min_length=1, max_length=100)
    sets: int = Field(ge=1, le=10, description="Number of sets")
    reps: Union[int, str] = Field(..., description="Target reps (number or range like '8-12')")
    rest_seconds: int = Field(default=60, ge=0, le=300, description="Rest between sets")
    weight_suggestion: Optional[str] = Field(
        default=None, description="Weight guidance (e.g., 'moderate', '70% 1RM')"
    )
    primary_muscles: list[MuscleGroup] = Field(default_factory=list)
    form_cues: list[str] = Field(default_factory=list, description="Key form points")
    modification_if_needed: Optional[str] = Field(
        default=None, description="Easier alternative if needed"
    )
    completed_sets: list[WorkoutSet] = Field(default_factory=list, description="Logged set data")

    @field_validator("form_cues")
    @classmethod
    def limit_form_cues(cls, v: list[str]) -> list[str]:
        """Limit form cues to 5."""
        return v[:5]


class Workout(BaseModel):
    """Complete workout plan."""

    id: Optional[str] = Field(default=None, description="Firestore document ID")
    user_id: str = Field(..., description="Reference to user")
    workout_name: str = Field(..., min_length=1, max_length=100)
    focus_area: WorkoutFocus = Field(default=WorkoutFocus.FULL_BODY)
    date: datetime = Field(default_factory=datetime.utcnow)
    planned_duration_minutes: int = Field(ge=10, le=180)
    actual_duration_minutes: Optional[int] = Field(default=None, ge=0)
    status: WorkoutStatus = Field(default=WorkoutStatus.PLANNED)

    warmup: list[WarmupExercise] = Field(default_factory=list)
    main_workout: list[Exercise] = Field(default_factory=list)
    cooldown: list[CooldownExercise] = Field(default_factory=list)

    coach_notes: Optional[str] = Field(default=None, max_length=500)
    safety_warnings: list[SafetyWarning] = Field(default_factory=list)
    confidence_score: float = Field(
        default=1.0, ge=0.0, le=1.0, description="Agent confidence in this workout"
    )
    generated_by_agent: bool = Field(default=True)

    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    @property
    def total_sets(self) -> int:
        """Calculate total sets in workout."""
        return sum(ex.sets for ex in self.main_workout)

    @property
    def total_exercises(self) -> int:
        """Count total exercises."""
        return len(self.main_workout)

    @property
    def estimated_volume(self) -> int:
        """Estimate total volume (sets * reps approximation)."""
        total = 0
        for ex in self.main_workout:
            reps = ex.reps if isinstance(ex.reps, int) else 10  # Default for ranges
            total += ex.sets * reps
        return total

    @property
    def has_critical_warnings(self) -> bool:
        """Check if workout has critical safety warnings."""
        return any(w.severity == SafetyWarningSeverity.CRITICAL for w in self.safety_warnings)

    def get_muscles_worked(self) -> set[MuscleGroup]:
        """Get all muscles targeted in this workout."""
        muscles = set()
        for ex in self.main_workout:
            muscles.update(ex.primary_muscles)
        return muscles

    def to_firestore_dict(self) -> dict:
        """Convert to Firestore-compatible dictionary."""
        data = self.model_dump(exclude={"id"})
        # Convert enums to strings
        data["focus_area"] = self.focus_area.value
        data["status"] = self.status.value
        data["safety_warnings"] = [
            {**w.model_dump(), "severity": w.severity.value}
            for w in self.safety_warnings
        ]
        for ex in data["main_workout"]:
            ex["primary_muscles"] = [m.value if hasattr(m, "value") else m for m in ex.get("primary_muscles", [])]
        return data

    @classmethod
    def from_firestore_dict(cls, doc_id: str, data: dict) -> "Workout":
        """Create Workout from Firestore document."""
        if "focus_area" in data:
            data["focus_area"] = WorkoutFocus(data["focus_area"])
        if "status" in data:
            data["status"] = WorkoutStatus(data["status"])
        if "safety_warnings" in data:
            data["safety_warnings"] = [
                SafetyWarning(**{**w, "severity": SafetyWarningSeverity(w["severity"])})
                for w in data["safety_warnings"]
            ]
        for ex in data.get("main_workout", []):
            if "primary_muscles" in ex:
                ex["primary_muscles"] = [MuscleGroup(m) for m in ex["primary_muscles"]]
        return cls(id=doc_id, **data)


class WorkoutGenerationRequest(BaseModel):
    """Request for workout generation."""

    user_id: str
    workout_type: Optional[WorkoutFocus] = None
    specific_request: Optional[str] = Field(
        default=None, description="User's specific request or focus"
    )
    energy_level: int = Field(default=7, ge=1, le=10, description="Current energy level")
    available_time_minutes: int = Field(default=45, ge=15, le=120)
    equipment_override: Optional[list[str]] = Field(
        default=None, description="Override user's default equipment for this session"
    )
