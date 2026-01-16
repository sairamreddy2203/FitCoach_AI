"""Application configuration management."""

import os
from enum import Enum
from functools import lru_cache
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Environment(str, Enum):
    """Application environment."""

    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Environment
    environment: Environment = Field(default=Environment.DEVELOPMENT)

    # Google Cloud / Vertex AI
    google_cloud_project: str = Field(default="demo-fitcoach")
    google_application_credentials: Optional[str] = Field(default=None)
    vertex_ai_location: str = Field(default="us-central1")
    gemini_model: str = Field(default="gemini-2.0-flash-exp")

    # Firebase
    firebase_project_id: Optional[str] = Field(default=None)
    firestore_emulator_host: Optional[str] = Field(default=None)

    # LLM Configuration
    use_mock_llm: bool = Field(default=False)
    mock_llm_delay_ms: int = Field(default=500)
    llm_max_retries: int = Field(default=3)
    llm_timeout_seconds: int = Field(default=30)
    llm_temperature: float = Field(default=0.7)
    llm_max_output_tokens: int = Field(default=4096)

    # Streamlit
    streamlit_server_port: int = Field(default=8501)

    # Safety limits
    max_workout_duration_minutes: int = Field(default=120)
    max_exercises_per_workout: int = Field(default=12)
    max_sets_per_exercise: int = Field(default=6)

    @property
    def is_development(self) -> bool:
        """Check if running in development mode."""
        return self.environment == Environment.DEVELOPMENT

    @property
    def is_production(self) -> bool:
        """Check if running in production mode."""
        return self.environment == Environment.PRODUCTION

    @property
    def use_firestore_emulator(self) -> bool:
        """Check if Firestore emulator should be used."""
        return self.firestore_emulator_host is not None

    @property
    def effective_project_id(self) -> str:
        """Get the effective Firebase/GCP project ID."""
        return self.firebase_project_id or self.google_cloud_project


@lru_cache()
def get_settings() -> Settings:
    """Get cached application settings."""
    return Settings()


def get_firestore_client_options() -> dict:
    """Get Firestore client initialization options."""
    settings = get_settings()
    options = {}

    if settings.use_firestore_emulator:
        # For emulator, we don't need credentials
        os.environ["FIRESTORE_EMULATOR_HOST"] = settings.firestore_emulator_host
    elif settings.google_application_credentials:
        options["credentials_file"] = settings.google_application_credentials

    return options
