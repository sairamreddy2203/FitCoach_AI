"""User repository for Firestore operations."""

from datetime import datetime
from typing import Optional

from google.cloud.firestore import Client as FirestoreClient
import structlog

from fitcoach.database.firebase_client import get_firestore_client
from fitcoach.models.user import UserProfile, FitnessData, UserPreferences

logger = structlog.get_logger(__name__)

USERS_COLLECTION = "users"


class UserRepository:
    """Repository for user profile operations."""

    def __init__(self, client: Optional[FirestoreClient] = None):
        self.client = client or get_firestore_client()
        self.collection = self.client.collection(USERS_COLLECTION)

    async def create(self, user: UserProfile) -> str:
        """Create a new user profile."""
        doc_ref = self.collection.document()
        user.id = doc_ref.id
        user.created_at = datetime.utcnow()
        user.updated_at = datetime.utcnow()

        doc_ref.set(user.to_firestore_dict())
        logger.info("User created", user_id=doc_ref.id, email=user.email)
        return doc_ref.id

    def create_sync(self, user: UserProfile) -> str:
        """Create a new user profile (sync version)."""
        doc_ref = self.collection.document()
        user.id = doc_ref.id
        user.created_at = datetime.utcnow()
        user.updated_at = datetime.utcnow()

        doc_ref.set(user.to_firestore_dict())
        logger.info("User created", user_id=doc_ref.id, email=user.email)
        return doc_ref.id

    async def get(self, user_id: str) -> Optional[UserProfile]:
        """Get user profile by ID."""
        doc = self.collection.document(user_id).get()
        if not doc.exists:
            logger.warning("User not found", user_id=user_id)
            return None
        return UserProfile.from_firestore_dict(doc.id, doc.to_dict())

    def get_sync(self, user_id: str) -> Optional[UserProfile]:
        """Get user profile by ID (sync version)."""
        doc = self.collection.document(user_id).get()
        if not doc.exists:
            logger.warning("User not found", user_id=user_id)
            return None
        return UserProfile.from_firestore_dict(doc.id, doc.to_dict())

    async def get_by_email(self, email: str) -> Optional[UserProfile]:
        """Get user profile by email."""
        docs = self.collection.where("email", "==", email).limit(1).stream()
        for doc in docs:
            return UserProfile.from_firestore_dict(doc.id, doc.to_dict())
        return None

    def get_by_email_sync(self, email: str) -> Optional[UserProfile]:
        """Get user profile by email (sync version)."""
        docs = self.collection.where("email", "==", email).limit(1).stream()
        for doc in docs:
            return UserProfile.from_firestore_dict(doc.id, doc.to_dict())
        return None

    async def update(self, user_id: str, updates: dict) -> bool:
        """Update user profile fields."""
        doc_ref = self.collection.document(user_id)
        if not doc_ref.get().exists:
            logger.warning("Cannot update: user not found", user_id=user_id)
            return False

        updates["updated_at"] = datetime.utcnow()
        doc_ref.update(updates)
        logger.info("User updated", user_id=user_id, fields=list(updates.keys()))
        return True

    def update_sync(self, user_id: str, updates: dict) -> bool:
        """Update user profile fields (sync version)."""
        doc_ref = self.collection.document(user_id)
        if not doc_ref.get().exists:
            logger.warning("Cannot update: user not found", user_id=user_id)
            return False

        updates["updated_at"] = datetime.utcnow()
        doc_ref.update(updates)
        logger.info("User updated", user_id=user_id, fields=list(updates.keys()))
        return True

    async def update_fitness_data(self, user_id: str, fitness_data: FitnessData) -> bool:
        """Update user's fitness data."""
        return await self.update(
            user_id,
            {"fitness_data": fitness_data.model_dump()},
        )

    async def update_preferences(self, user_id: str, preferences: UserPreferences) -> bool:
        """Update user's preferences."""
        return await self.update(
            user_id,
            {"preferences": preferences.model_dump()},
        )

    async def delete(self, user_id: str) -> bool:
        """Delete user profile and all subcollections."""
        doc_ref = self.collection.document(user_id)
        if not doc_ref.get().exists:
            logger.warning("Cannot delete: user not found", user_id=user_id)
            return False

        # Delete subcollections first
        for subcoll_name in ["workouts", "feedback", "progress_snapshots"]:
            subcoll = doc_ref.collection(subcoll_name)
            for doc in subcoll.stream():
                doc.reference.delete()

        # Delete main document
        doc_ref.delete()
        logger.info("User deleted", user_id=user_id)
        return True

    def delete_sync(self, user_id: str) -> bool:
        """Delete user profile (sync version)."""
        doc_ref = self.collection.document(user_id)
        if not doc_ref.get().exists:
            return False

        for subcoll_name in ["workouts", "feedback", "progress_snapshots"]:
            subcoll = doc_ref.collection(subcoll_name)
            for doc in subcoll.stream():
                doc.reference.delete()

        doc_ref.delete()
        logger.info("User deleted", user_id=user_id)
        return True

    async def exists(self, user_id: str) -> bool:
        """Check if user exists."""
        return self.collection.document(user_id).get().exists

    def exists_sync(self, user_id: str) -> bool:
        """Check if user exists (sync version)."""
        return self.collection.document(user_id).get().exists

    async def get_or_create(
        self,
        email: str,
        display_name: str,
        fitness_data: FitnessData,
        preferences: Optional[UserPreferences] = None,
    ) -> UserProfile:
        """Get existing user or create new one."""
        existing = await self.get_by_email(email)
        if existing:
            return existing

        user = UserProfile(
            email=email,
            display_name=display_name,
            fitness_data=fitness_data,
            preferences=preferences or UserPreferences(),
        )
        user_id = await self.create(user)
        user.id = user_id
        return user

    def get_or_create_sync(
        self,
        email: str,
        display_name: str,
        fitness_data: FitnessData,
        preferences: Optional[UserPreferences] = None,
    ) -> UserProfile:
        """Get existing user or create new one (sync version)."""
        existing = self.get_by_email_sync(email)
        if existing:
            return existing

        user = UserProfile(
            email=email,
            display_name=display_name,
            fitness_data=fitness_data,
            preferences=preferences or UserPreferences(),
        )
        user_id = self.create_sync(user)
        user.id = user_id
        return user
