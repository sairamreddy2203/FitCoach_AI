"""User-related Pydantic models."""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class FitnessLevel(str, Enum):
    """User fitness level classification."""

    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class FitnessGoal(str, Enum):
    """Primary fitness goals."""

    STRENGTH = "strength"
    HYPERTROPHY = "hypertrophy"
    ENDURANCE = "endurance"
    WEIGHT_LOSS = "weight_loss"
    GENERAL_FITNESS = "general_fitness"
    ATHLETIC_PERFORMANCE = "athletic_performance"


class Equipment(str, Enum):
    """Available equipment options."""

    BODYWEIGHT = "bodyweight"
    DUMBBELLS = "dumbbells"
    BARBELL = "barbell"
    KETTLEBELLS = "kettlebells"
    RESISTANCE_BANDS = "resistance_bands"
    PULL_UP_BAR = "pull_up_bar"
    BENCH = "bench"
    CABLE_MACHINE = "cable_machine"
    FULL_GYM = "full_gym"


class InjurySeverity(str, Enum):
    """Injury severity levels."""

    MILD = "mild"
    MODERATE = "moderate"
    SEVERE = "severe"


class Injury(BaseModel):
    """User injury information."""

    body_part: str = Field(..., description="Affected body part (e.g., 'lower_back', 'left_knee')")
    severity: InjurySeverity = Field(default=InjurySeverity.MILD)
    notes: Optional[str] = Field(default=None, description="Additional details about the injury")
    date_reported: datetime = Field(default_factory=datetime.utcnow)

    @field_validator("body_part")
    @classmethod
    def validate_body_part(cls, v: str) -> str:
        """Normalize body part names."""
        return v.lower().strip().replace(" ", "_")


class FitnessData(BaseModel):
    """User's fitness-related data."""

    age: int = Field(..., ge=13, le=100, description="User's age in years")
    weight_kg: float = Field(..., gt=20, lt=300, description="Weight in kilograms")
    height_cm: Optional[float] = Field(default=None, gt=100, lt=250, description="Height in cm")
    fitness_level: FitnessLevel = Field(default=FitnessLevel.BEGINNER)
    primary_goal: FitnessGoal = Field(default=FitnessGoal.GENERAL_FITNESS)
    secondary_goals: list[FitnessGoal] = Field(default_factory=list)
    injuries: list[Injury] = Field(default_factory=list)
    medical_conditions: list[str] = Field(
        default_factory=list, description="Non-specific medical notes (no diagnosis)"
    )

    @field_validator("secondary_goals")
    @classmethod
    def validate_secondary_goals(cls, v: list[FitnessGoal], info) -> list[FitnessGoal]:
        """Ensure secondary goals don't include primary goal."""
        primary = info.data.get("primary_goal")
        if primary and primary in v:
            v = [g for g in v if g != primary]
        return v[:3]  # Limit to 3 secondary goals


class UserPreferences(BaseModel):
    """User workout preferences."""

    equipment_available: list[Equipment] = Field(
        default_factory=lambda: [Equipment.BODYWEIGHT],
        description="Equipment user has access to",
    )
    days_per_week: int = Field(default=3, ge=1, le=7, description="Preferred training days")
    session_duration_minutes: int = Field(
        default=45, ge=15, le=120, description="Preferred session length"
    )
    preferred_workout_time: Optional[str] = Field(
        default=None, description="Preferred time (morning, afternoon, evening)"
    )
    excluded_exercises: list[str] = Field(
        default_factory=list, description="Exercises user wants to avoid"
    )


class UserProfile(BaseModel):
    """Complete user profile."""

    id: Optional[str] = Field(default=None, description="Firestore document ID")
    email: str = Field(..., description="User email address")
    display_name: str = Field(..., min_length=1, max_length=100)
    fitness_data: FitnessData
    preferences: UserPreferences = Field(default_factory=UserPreferences)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    def has_injury(self, body_part: str) -> bool:
        """Check if user has an injury affecting a specific body part."""
        normalized = body_part.lower().strip().replace(" ", "_")
        return any(inj.body_part == normalized for inj in self.fitness_data.injuries)

    def get_injury_severity(self, body_part: str) -> Optional[InjurySeverity]:
        """Get the severity of an injury for a body part."""
        normalized = body_part.lower().strip().replace(" ", "_")
        for inj in self.fitness_data.injuries:
            if inj.body_part == normalized:
                return inj.severity
        return None

    def to_firestore_dict(self) -> dict:
        """Convert to Firestore-compatible dictionary."""
        data = self.model_dump(exclude={"id"})
        # Convert enums to strings
        data["fitness_data"]["fitness_level"] = self.fitness_data.fitness_level.value
        data["fitness_data"]["primary_goal"] = self.fitness_data.primary_goal.value
        data["fitness_data"]["secondary_goals"] = [g.value for g in self.fitness_data.secondary_goals]
        data["fitness_data"]["injuries"] = [
            {**inj.model_dump(), "severity": inj.severity.value}
            for inj in self.fitness_data.injuries
        ]
        data["preferences"]["equipment_available"] = [
            e.value for e in self.preferences.equipment_available
        ]
        return data

    @classmethod
    def from_firestore_dict(cls, doc_id: str, data: dict) -> "UserProfile":
        """Create UserProfile from Firestore document."""
        # Convert string values back to enums
        if "fitness_data" in data:
            fd = data["fitness_data"]
            if "fitness_level" in fd:
                fd["fitness_level"] = FitnessLevel(fd["fitness_level"])
            if "primary_goal" in fd:
                fd["primary_goal"] = FitnessGoal(fd["primary_goal"])
            if "secondary_goals" in fd:
                fd["secondary_goals"] = [FitnessGoal(g) for g in fd["secondary_goals"]]
            if "injuries" in fd:
                fd["injuries"] = [
                    Injury(**{**inj, "severity": InjurySeverity(inj["severity"])})
                    for inj in fd["injuries"]
                ]
        if "preferences" in data:
            prefs = data["preferences"]
            if "equipment_available" in prefs:
                prefs["equipment_available"] = [
                    Equipment(e) for e in prefs["equipment_available"]
                ]
        return cls(id=doc_id, **data)
