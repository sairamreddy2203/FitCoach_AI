"""Feedback-related Pydantic models."""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class DifficultyRating(int, Enum):
    """Workout difficulty perception."""

    TOO_EASY = 1
    SLIGHTLY_EASY = 2
    JUST_RIGHT = 3
    SLIGHTLY_HARD = 4
    TOO_HARD = 5


class SorenessLevel(int, Enum):
    """Muscle soreness scale."""

    NONE = 0
    MINIMAL = 1
    LIGHT = 2
    MODERATE = 3
    SIGNIFICANT = 4
    SEVERE = 5


class SorenessReport(BaseModel):
    """Muscle soreness for a specific body part."""

    body_part: str = Field(..., description="Muscle group or body area")
    level: SorenessLevel = Field(default=SorenessLevel.NONE)
    notes: Optional[str] = None

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "body_part": self.body_part,
            "level": self.level.value,
            "notes": self.notes,
        }


class WorkoutFeedback(BaseModel):
    """Post-workout feedback from user."""

    id: Optional[str] = Field(default=None, description="Firestore document ID")
    user_id: str = Field(..., description="Reference to user")
    workout_id: str = Field(..., description="Reference to workout")
    date: datetime = Field(default_factory=datetime.utcnow)

    # Ratings
    overall_rating: int = Field(ge=1, le=5, description="Overall satisfaction 1-5 stars")
    difficulty_rating: DifficultyRating = Field(
        default=DifficultyRating.JUST_RIGHT,
        description="Perceived difficulty",
    )

    # Energy tracking
    energy_before: int = Field(ge=1, le=10, description="Energy level before workout")
    energy_after: int = Field(ge=1, le=10, description="Energy level after workout")

    # Completion
    completed_all_exercises: bool = Field(default=True)
    exercises_skipped: list[str] = Field(
        default_factory=list, description="Names of skipped exercises"
    )
    exercises_modified: list[str] = Field(
        default_factory=list, description="Names of modified exercises"
    )

    # Soreness (day after)
    soreness_reports: list[SorenessReport] = Field(default_factory=list)

    # Text feedback
    notes: Optional[str] = Field(default=None, max_length=1000)
    what_went_well: Optional[str] = Field(default=None, max_length=500)
    what_to_improve: Optional[str] = Field(default=None, max_length=500)

    # Would repeat
    would_repeat: bool = Field(default=True, description="Would do this workout again")

    created_at: datetime = Field(default_factory=datetime.utcnow)

    @property
    def was_too_hard(self) -> bool:
        """Check if workout was perceived as too difficult."""
        return self.difficulty_rating in [DifficultyRating.SLIGHTLY_HARD, DifficultyRating.TOO_HARD]

    @property
    def was_too_easy(self) -> bool:
        """Check if workout was perceived as too easy."""
        return self.difficulty_rating in [DifficultyRating.TOO_EASY, DifficultyRating.SLIGHTLY_EASY]

    @property
    def energy_change(self) -> int:
        """Calculate energy change from workout."""
        return self.energy_after - self.energy_before

    @property
    def has_significant_soreness(self) -> bool:
        """Check if any muscle group has significant soreness."""
        return any(
            s.level >= SorenessLevel.SIGNIFICANT for s in self.soreness_reports
        )

    def get_adjustment_signals(self) -> dict:
        """Get signals for workout adjustment."""
        return {
            "increase_difficulty": self.was_too_easy and self.overall_rating >= 4,
            "decrease_difficulty": self.was_too_hard or self.overall_rating <= 2,
            "needs_recovery": self.has_significant_soreness or self.energy_change < -3,
            "good_response": (
                self.difficulty_rating == DifficultyRating.JUST_RIGHT
                and self.overall_rating >= 4
                and self.would_repeat
            ),
        }

    def to_firestore_dict(self) -> dict:
        """Convert to Firestore-compatible dictionary."""
        data = self.model_dump(exclude={"id"})
        data["difficulty_rating"] = self.difficulty_rating.value
        data["soreness_reports"] = [s.to_dict() for s in self.soreness_reports]
        return data

    @classmethod
    def from_firestore_dict(cls, doc_id: str, data: dict) -> "WorkoutFeedback":
        """Create WorkoutFeedback from Firestore document."""
        if "difficulty_rating" in data:
            data["difficulty_rating"] = DifficultyRating(data["difficulty_rating"])
        if "soreness_reports" in data:
            data["soreness_reports"] = [
                SorenessReport(
                    body_part=s["body_part"],
                    level=SorenessLevel(s["level"]),
                    notes=s.get("notes"),
                )
                for s in data["soreness_reports"]
            ]
        return cls(id=doc_id, **data)


class ProgressSnapshot(BaseModel):
    """Periodic progress summary."""

    id: Optional[str] = Field(default=None)
    user_id: str
    date: datetime = Field(default_factory=datetime.utcnow)
    period: str = Field(default="weekly", description="weekly or monthly")

    # Workout metrics
    workouts_completed: int = Field(default=0, ge=0)
    workouts_planned: int = Field(default=0, ge=0)
    total_duration_minutes: int = Field(default=0, ge=0)
    total_volume: int = Field(default=0, ge=0, description="Total sets * reps")

    # Averages
    avg_rpe: Optional[float] = Field(default=None, ge=1, le=10)
    avg_difficulty_rating: Optional[float] = Field(default=None, ge=1, le=5)
    avg_satisfaction: Optional[float] = Field(default=None, ge=1, le=5)

    # Personal records
    prs_achieved: list[dict] = Field(
        default_factory=list,
        description="List of PRs: {exercise, weight_kg, reps, date}",
    )

    # Body measurements (optional)
    body_weight_kg: Optional[float] = Field(default=None)
    notes: Optional[str] = None

    @property
    def adherence_rate(self) -> float:
        """Calculate workout adherence percentage."""
        if self.workouts_planned == 0:
            return 0.0
        return min(self.workouts_completed / self.workouts_planned, 1.0)

    def to_firestore_dict(self) -> dict:
        """Convert to Firestore-compatible dictionary."""
        return self.model_dump(exclude={"id"})

    @classmethod
    def from_firestore_dict(cls, doc_id: str, data: dict) -> "ProgressSnapshot":
        """Create ProgressSnapshot from Firestore document."""
        return cls(id=doc_id, **data)
