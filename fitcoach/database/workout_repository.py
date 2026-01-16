"""Workout repository for Firestore operations."""

from datetime import datetime, timedelta
from typing import Optional

from google.cloud.firestore import Client as FirestoreClient, Query
import structlog

from fitcoach.database.firebase_client import get_firestore_client
from fitcoach.models.workout import Workout, WorkoutStatus
from fitcoach.models.feedback import WorkoutFeedback, ProgressSnapshot

logger = structlog.get_logger(__name__)

USERS_COLLECTION = "users"
WORKOUTS_SUBCOLLECTION = "workouts"
FEEDBACK_SUBCOLLECTION = "feedback"
PROGRESS_SUBCOLLECTION = "progress_snapshots"


class WorkoutRepository:
    """Repository for workout operations."""

    def __init__(self, client: Optional[FirestoreClient] = None):
        self.client = client or get_firestore_client()

    def _get_workouts_collection(self, user_id: str):
        """Get workouts subcollection for a user."""
        return (
            self.client.collection(USERS_COLLECTION)
            .document(user_id)
            .collection(WORKOUTS_SUBCOLLECTION)
        )

    def _get_feedback_collection(self, user_id: str):
        """Get feedback subcollection for a user."""
        return (
            self.client.collection(USERS_COLLECTION)
            .document(user_id)
            .collection(FEEDBACK_SUBCOLLECTION)
        )

    def _get_progress_collection(self, user_id: str):
        """Get progress snapshots subcollection for a user."""
        return (
            self.client.collection(USERS_COLLECTION)
            .document(user_id)
            .collection(PROGRESS_SUBCOLLECTION)
        )

    # Workout CRUD operations

    def create_workout(self, workout: Workout) -> str:
        """Create a new workout."""
        collection = self._get_workouts_collection(workout.user_id)
        doc_ref = collection.document()
        workout.id = doc_ref.id
        workout.created_at = datetime.utcnow()
        workout.updated_at = datetime.utcnow()

        doc_ref.set(workout.to_firestore_dict())
        logger.info(
            "Workout created",
            workout_id=doc_ref.id,
            user_id=workout.user_id,
            name=workout.workout_name,
        )
        return doc_ref.id

    def get_workout(self, user_id: str, workout_id: str) -> Optional[Workout]:
        """Get workout by ID."""
        doc = self._get_workouts_collection(user_id).document(workout_id).get()
        if not doc.exists:
            return None
        return Workout.from_firestore_dict(doc.id, doc.to_dict())

    def update_workout(self, user_id: str, workout_id: str, updates: dict) -> bool:
        """Update workout fields."""
        doc_ref = self._get_workouts_collection(user_id).document(workout_id)
        if not doc_ref.get().exists:
            return False

        updates["updated_at"] = datetime.utcnow()
        doc_ref.update(updates)
        logger.info("Workout updated", workout_id=workout_id, fields=list(updates.keys()))
        return True

    def delete_workout(self, user_id: str, workout_id: str) -> bool:
        """Delete workout."""
        doc_ref = self._get_workouts_collection(user_id).document(workout_id)
        if not doc_ref.get().exists:
            return False

        doc_ref.delete()
        logger.info("Workout deleted", workout_id=workout_id)
        return True

    def complete_workout(
        self,
        user_id: str,
        workout_id: str,
        actual_duration_minutes: Optional[int] = None,
    ) -> bool:
        """Mark workout as completed."""
        return self.update_workout(
            user_id,
            workout_id,
            {
                "status": WorkoutStatus.COMPLETED.value,
                "actual_duration_minutes": actual_duration_minutes,
            },
        )

    def skip_workout(self, user_id: str, workout_id: str) -> bool:
        """Mark workout as skipped."""
        return self.update_workout(
            user_id,
            workout_id,
            {"status": WorkoutStatus.SKIPPED.value},
        )

    # Query operations

    def get_recent_workouts(
        self,
        user_id: str,
        days: int = 14,
        limit: int = 20,
    ) -> list[Workout]:
        """Get recent workouts within specified days."""
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        collection = self._get_workouts_collection(user_id)

        docs = (
            collection.where("date", ">=", cutoff_date)
            .order_by("date", direction=Query.DESCENDING)
            .limit(limit)
            .stream()
        )

        return [Workout.from_firestore_dict(doc.id, doc.to_dict()) for doc in docs]

    def get_completed_workouts(
        self,
        user_id: str,
        days: int = 30,
        limit: int = 50,
    ) -> list[Workout]:
        """Get completed workouts within specified days."""
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        collection = self._get_workouts_collection(user_id)

        docs = (
            collection.where("status", "==", WorkoutStatus.COMPLETED.value)
            .where("date", ">=", cutoff_date)
            .order_by("date", direction=Query.DESCENDING)
            .limit(limit)
            .stream()
        )

        return [Workout.from_firestore_dict(doc.id, doc.to_dict()) for doc in docs]

    def get_workouts_by_focus(
        self,
        user_id: str,
        focus_area: str,
        limit: int = 10,
    ) -> list[Workout]:
        """Get workouts by focus area."""
        collection = self._get_workouts_collection(user_id)
        docs = (
            collection.where("focus_area", "==", focus_area)
            .order_by("date", direction=Query.DESCENDING)
            .limit(limit)
            .stream()
        )
        return [Workout.from_firestore_dict(doc.id, doc.to_dict()) for doc in docs]

    def count_workouts_since(self, user_id: str, since_date: datetime) -> int:
        """Count workouts since a date."""
        collection = self._get_workouts_collection(user_id)
        docs = collection.where("date", ">=", since_date).stream()
        return sum(1 for _ in docs)

    def get_last_workout(self, user_id: str) -> Optional[Workout]:
        """Get the most recent workout."""
        collection = self._get_workouts_collection(user_id)
        docs = (
            collection.order_by("date", direction=Query.DESCENDING).limit(1).stream()
        )
        for doc in docs:
            return Workout.from_firestore_dict(doc.id, doc.to_dict())
        return None

    def get_days_since_rest(self, user_id: str) -> int:
        """Calculate days since last rest day."""
        today = datetime.utcnow().date()
        collection = self._get_workouts_collection(user_id)

        # Get last 14 days of workouts
        cutoff = datetime.utcnow() - timedelta(days=14)
        docs = (
            collection.where("date", ">=", cutoff)
            .where("status", "==", WorkoutStatus.COMPLETED.value)
            .order_by("date", direction=Query.DESCENDING)
            .stream()
        )

        workout_dates = set()
        for doc in docs:
            data = doc.to_dict()
            if "date" in data:
                workout_date = data["date"]
                if hasattr(workout_date, "date"):
                    workout_dates.add(workout_date.date())

        # Count consecutive days
        consecutive = 0
        check_date = today
        while check_date in workout_dates:
            consecutive += 1
            check_date -= timedelta(days=1)

        return consecutive

    # Feedback operations

    def create_feedback(self, feedback: WorkoutFeedback) -> str:
        """Create workout feedback."""
        collection = self._get_feedback_collection(feedback.user_id)
        doc_ref = collection.document()
        feedback.id = doc_ref.id
        feedback.created_at = datetime.utcnow()

        doc_ref.set(feedback.to_firestore_dict())
        logger.info(
            "Feedback created",
            feedback_id=doc_ref.id,
            workout_id=feedback.workout_id,
        )
        return doc_ref.id

    def get_feedback(self, user_id: str, feedback_id: str) -> Optional[WorkoutFeedback]:
        """Get feedback by ID."""
        doc = self._get_feedback_collection(user_id).document(feedback_id).get()
        if not doc.exists:
            return None
        return WorkoutFeedback.from_firestore_dict(doc.id, doc.to_dict())

    def get_feedback_for_workout(
        self, user_id: str, workout_id: str
    ) -> Optional[WorkoutFeedback]:
        """Get feedback for a specific workout."""
        collection = self._get_feedback_collection(user_id)
        docs = collection.where("workout_id", "==", workout_id).limit(1).stream()
        for doc in docs:
            return WorkoutFeedback.from_firestore_dict(doc.id, doc.to_dict())
        return None

    def get_recent_feedback(
        self,
        user_id: str,
        days: int = 30,
        limit: int = 20,
    ) -> list[WorkoutFeedback]:
        """Get recent feedback."""
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        collection = self._get_feedback_collection(user_id)

        docs = (
            collection.where("date", ">=", cutoff_date)
            .order_by("date", direction=Query.DESCENDING)
            .limit(limit)
            .stream()
        )

        return [WorkoutFeedback.from_firestore_dict(doc.id, doc.to_dict()) for doc in docs]

    # Progress operations

    def create_progress_snapshot(self, snapshot: ProgressSnapshot) -> str:
        """Create progress snapshot."""
        collection = self._get_progress_collection(snapshot.user_id)
        doc_ref = collection.document()
        snapshot.id = doc_ref.id

        doc_ref.set(snapshot.to_firestore_dict())
        logger.info(
            "Progress snapshot created",
            snapshot_id=doc_ref.id,
            period=snapshot.period,
        )
        return doc_ref.id

    def get_progress_snapshots(
        self,
        user_id: str,
        period: str = "weekly",
        limit: int = 12,
    ) -> list[ProgressSnapshot]:
        """Get progress snapshots."""
        collection = self._get_progress_collection(user_id)
        docs = (
            collection.where("period", "==", period)
            .order_by("date", direction=Query.DESCENDING)
            .limit(limit)
            .stream()
        )
        return [ProgressSnapshot.from_firestore_dict(doc.id, doc.to_dict()) for doc in docs]

    def get_latest_progress_snapshot(
        self,
        user_id: str,
        period: str = "weekly",
    ) -> Optional[ProgressSnapshot]:
        """Get most recent progress snapshot."""
        snapshots = self.get_progress_snapshots(user_id, period, limit=1)
        return snapshots[0] if snapshots else None

    # Analytics helpers

    def calculate_weekly_stats(self, user_id: str) -> dict:
        """Calculate stats for the current week."""
        week_ago = datetime.utcnow() - timedelta(days=7)
        workouts = self.get_recent_workouts(user_id, days=7)
        feedback_list = self.get_recent_feedback(user_id, days=7)

        completed = [w for w in workouts if w.status == WorkoutStatus.COMPLETED]

        total_duration = sum(
            w.actual_duration_minutes or w.planned_duration_minutes
            for w in completed
        )
        total_volume = sum(w.estimated_volume for w in completed)

        avg_rating = None
        if feedback_list:
            avg_rating = sum(f.overall_rating for f in feedback_list) / len(feedback_list)

        return {
            "workouts_completed": len(completed),
            "total_duration_minutes": total_duration,
            "total_volume": total_volume,
            "avg_rating": avg_rating,
            "days_since_rest": self.get_days_since_rest(user_id),
        }
