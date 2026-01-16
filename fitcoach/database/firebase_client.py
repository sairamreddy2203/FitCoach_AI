"""Firebase/Firestore client initialization."""

import os
from functools import lru_cache
from typing import Optional

import firebase_admin
from firebase_admin import credentials, firestore
from google.cloud.firestore import Client as FirestoreClient

from fitcoach.config.settings import get_settings
import structlog

logger = structlog.get_logger(__name__)


class FirebaseClientError(Exception):
    """Firebase client initialization error."""

    pass


def _initialize_firebase_app() -> firebase_admin.App:
    """Initialize Firebase Admin SDK."""
    settings = get_settings()

    # Check if already initialized
    try:
        return firebase_admin.get_app()
    except ValueError:
        pass  # App not initialized yet

    # Check for emulator mode
    if settings.use_firestore_emulator:
        logger.info(
            "Using Firestore emulator",
            emulator_host=settings.firestore_emulator_host,
        )
        os.environ["FIRESTORE_EMULATOR_HOST"] = settings.firestore_emulator_host

        # Initialize with project ID only (no credentials needed for emulator)
        return firebase_admin.initialize_app(
            options={"projectId": settings.effective_project_id}
        )

    # Production/staging mode - need real credentials
    cred = None

    # Try service account file first
    if settings.google_application_credentials:
        cred_path = settings.google_application_credentials
        if os.path.exists(cred_path):
            logger.info("Using service account credentials", path=cred_path)
            cred = credentials.Certificate(cred_path)
        else:
            logger.warning(
                "Credentials file not found, trying default credentials",
                path=cred_path,
            )

    # Fall back to Application Default Credentials (ADC)
    if cred is None:
        logger.info("Using Application Default Credentials")
        cred = credentials.ApplicationDefault()

    return firebase_admin.initialize_app(
        cred,
        options={"projectId": settings.effective_project_id},
    )


@lru_cache()
def get_firestore_client() -> FirestoreClient:
    """Get Firestore client instance (cached)."""
    _initialize_firebase_app()
    return firestore.client()


def get_firestore_client_uncached() -> FirestoreClient:
    """Get a new Firestore client instance (not cached)."""
    _initialize_firebase_app()
    return firestore.client()


class FirestoreTransaction:
    """Context manager for Firestore transactions."""

    def __init__(self, client: Optional[FirestoreClient] = None):
        self.client = client or get_firestore_client()
        self.transaction = None

    def __enter__(self):
        self.transaction = self.client.transaction()
        return self.transaction

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            logger.error(
                "Transaction failed",
                error_type=exc_type.__name__,
                error=str(exc_val),
            )
        return False  # Don't suppress exceptions


def health_check() -> dict:
    """Check Firebase/Firestore connectivity."""
    try:
        client = get_firestore_client()
        # Try to list collections (lightweight operation)
        collections = list(client.collections())
        return {
            "status": "healthy",
            "collections_count": len(collections),
            "emulator_mode": get_settings().use_firestore_emulator,
        }
    except Exception as e:
        logger.error("Firebase health check failed", error=str(e))
        return {
            "status": "unhealthy",
            "error": str(e),
            "emulator_mode": get_settings().use_firestore_emulator,
        }
