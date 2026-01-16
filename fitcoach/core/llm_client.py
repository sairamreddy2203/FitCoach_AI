"""Vertex AI Gemini client wrapper."""

import json
from typing import Any, Optional, Type, TypeVar

import structlog
from pydantic import BaseModel
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
)

from fitcoach.config.settings import get_settings

logger = structlog.get_logger(__name__)

T = TypeVar("T", bound=BaseModel)


class LLMError(Exception):
    """Base LLM error."""

    pass


class LLMConnectionError(LLMError):
    """Connection to LLM failed."""

    pass


class LLMResponseError(LLMError):
    """LLM returned invalid response."""

    pass


class LLMClient:
    """Vertex AI Gemini client with retry logic and structured output parsing."""

    def __init__(
        self,
        model_name: Optional[str] = None,
        temperature: Optional[float] = None,
        max_output_tokens: Optional[int] = None,
    ):
        self.settings = get_settings()
        self.model_name = model_name or self.settings.gemini_model
        self.temperature = temperature or self.settings.llm_temperature
        self.max_output_tokens = max_output_tokens or self.settings.llm_max_output_tokens
        self._model = None
        self._initialized = False

    def _initialize(self):
        """Initialize Vertex AI client."""
        if self._initialized:
            return

        if self.settings.use_mock_llm:
            logger.info("Using mock LLM client")
            self._initialized = True
            return

        try:
            import vertexai
            from vertexai.generative_models import GenerativeModel

            vertexai.init(
                project=self.settings.google_cloud_project,
                location=self.settings.vertex_ai_location,
            )

            self._model = GenerativeModel(
                self.model_name,
                generation_config={
                    "temperature": self.temperature,
                    "max_output_tokens": self.max_output_tokens,
                    "response_mime_type": "application/json",
                },
            )
            self._initialized = True
            logger.info(
                "Vertex AI initialized",
                model=self.model_name,
                project=self.settings.google_cloud_project,
            )
        except Exception as e:
            logger.error("Failed to initialize Vertex AI", error=str(e))
            raise LLMConnectionError(f"Failed to initialize Vertex AI: {e}")

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((LLMConnectionError,)),
    )
    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        response_schema: Optional[dict] = None,
    ) -> dict:
        """Generate response from LLM."""
        self._initialize()

        if self.settings.use_mock_llm:
            return self._mock_response(system_prompt, user_prompt)

        try:
            full_prompt = f"{system_prompt}\n\n{user_prompt}"

            response = self._model.generate_content(full_prompt)

            # Parse JSON response
            response_text = response.text.strip()

            # Handle markdown code blocks
            if response_text.startswith("```json"):
                response_text = response_text[7:]
            if response_text.startswith("```"):
                response_text = response_text[3:]
            if response_text.endswith("```"):
                response_text = response_text[:-3]

            result = json.loads(response_text.strip())

            logger.debug(
                "LLM response generated",
                prompt_length=len(full_prompt),
                response_length=len(response_text),
            )

            return result

        except json.JSONDecodeError as e:
            logger.error("Failed to parse LLM response as JSON", error=str(e))
            raise LLMResponseError(f"Invalid JSON response: {e}")
        except Exception as e:
            logger.error("LLM generation failed", error=str(e))
            raise LLMError(f"Generation failed: {e}")

    def generate_typed(
        self,
        system_prompt: str,
        user_prompt: str,
        response_type: Type[T],
    ) -> T:
        """Generate response and parse into Pydantic model."""
        response = self.generate(system_prompt, user_prompt)
        try:
            return response_type.model_validate(response)
        except Exception as e:
            logger.error(
                "Failed to parse response into model",
                model=response_type.__name__,
                error=str(e),
            )
            raise LLMResponseError(f"Failed to parse into {response_type.__name__}: {e}")

    def _mock_response(self, system_prompt: str, user_prompt: str) -> dict:
        """Generate mock response for testing."""
        import asyncio
        import time

        # Simulate latency
        time.sleep(self.settings.mock_llm_delay_ms / 1000)

        # Determine response type based on prompt content
        prompt_lower = system_prompt.lower() + user_prompt.lower()

        if "workout" in prompt_lower and "safety" not in prompt_lower:
            return self._mock_workout_response()
        elif "safety" in prompt_lower:
            return self._mock_safety_response()
        elif "recovery" in prompt_lower:
            return self._mock_recovery_response()
        elif "progress" in prompt_lower:
            return self._mock_progress_response()
        else:
            return {"message": "Mock response", "status": "success"}

    def _mock_workout_response(self) -> dict:
        """Mock workout generation response."""
        return {
            "workout_name": "Full Body Strength",
            "focus_area": "full_body",
            "estimated_duration_minutes": 45,
            "warmup": [
                {"exercise": "Jumping Jacks", "duration_seconds": 60, "notes": "Light pace"},
                {"exercise": "Arm Circles", "duration_seconds": 30, "notes": "Both directions"},
                {"exercise": "Bodyweight Squats", "duration_seconds": 45, "notes": "Focus on form"},
            ],
            "main_workout": [
                {
                    "exercise": "Goblet Squat",
                    "sets": 3,
                    "reps": 10,
                    "rest_seconds": 60,
                    "weight_suggestion": "Moderate - challenging but maintainable",
                    "form_cues": ["Keep chest up", "Knees track over toes", "Full depth"],
                    "modification_if_needed": "Bodyweight squats",
                },
                {
                    "exercise": "Push-ups",
                    "sets": 3,
                    "reps": "8-12",
                    "rest_seconds": 60,
                    "weight_suggestion": "Bodyweight",
                    "form_cues": ["Tight core", "Elbows at 45 degrees", "Full range"],
                    "modification_if_needed": "Knee push-ups",
                },
                {
                    "exercise": "Dumbbell Row",
                    "sets": 3,
                    "reps": 10,
                    "rest_seconds": 60,
                    "weight_suggestion": "Moderate weight",
                    "form_cues": ["Squeeze shoulder blade", "Controlled movement"],
                    "modification_if_needed": "Resistance band rows",
                },
                {
                    "exercise": "Lunges",
                    "sets": 3,
                    "reps": "8 each leg",
                    "rest_seconds": 60,
                    "weight_suggestion": "Bodyweight or light dumbbells",
                    "form_cues": ["Keep front knee stable", "Upright torso"],
                    "modification_if_needed": "Static lunges",
                },
                {
                    "exercise": "Plank",
                    "sets": 3,
                    "reps": "30 seconds",
                    "rest_seconds": 45,
                    "weight_suggestion": "Bodyweight",
                    "form_cues": ["Flat back", "Engaged core", "Don't hold breath"],
                    "modification_if_needed": "Knee plank",
                },
            ],
            "cooldown": [
                {"exercise": "Quad Stretch", "duration_seconds": 30},
                {"exercise": "Hamstring Stretch", "duration_seconds": 30},
                {"exercise": "Chest Stretch", "duration_seconds": 30},
                {"exercise": "Child's Pose", "duration_seconds": 45},
            ],
            "coach_notes": "Great balanced workout! Focus on form over speed. Rest as needed between sets.",
        }

    def _mock_safety_response(self) -> dict:
        """Mock safety validation response."""
        return {
            "is_safe": True,
            "confidence_score": 0.92,
            "warnings": [],
            "modifications": [],
            "self_check_prompts": [
                "Do you feel any pain or discomfort before starting?",
                "Have you eaten and hydrated adequately?",
                "Is this a good energy day for this workout intensity?",
            ],
        }

    def _mock_recovery_response(self) -> dict:
        """Mock recovery recommendation response."""
        return {
            "needs_rest": False,
            "recommendation_type": "normal_training",
            "reasoning": "Training load is appropriate. No signs of overtraining.",
            "if_training_today": {
                "max_intensity": "moderate",
                "recommended_volume_reduction": "0%",
                "focus_areas": ["strength", "hypertrophy"],
            },
            "recovery_activities": [
                {
                    "activity": "Light stretching",
                    "duration_minutes": 10,
                    "benefit": "Maintain flexibility",
                }
            ],
            "notes": "Good to train today. Listen to your body during the workout.",
        }

    def _mock_progress_response(self) -> dict:
        """Mock progress analysis response."""
        return {
            "overall_progress": "good",
            "adherence_rate": 0.85,
            "progression_insights": [
                {
                    "exercise": "Squat",
                    "trend": "improving",
                    "data_points": "Weight increased 5kg over 4 weeks",
                    "recommendation": "Continue current progression",
                }
            ],
            "muscle_group_balance": {
                "push_pull_ratio": 1.1,
                "upper_lower_ratio": 0.9,
                "notes": "Slight upper body emphasis, consider adding more leg work",
            },
            "recommendations_for_next_phase": [
                "Increase squat volume by 1 set per session",
                "Add dedicated mobility work",
            ],
            "exercises_to_progress": ["Bench Press", "Deadlift"],
            "exercises_to_modify": [],
        }


# Singleton instance
_llm_client: Optional[LLMClient] = None


def get_llm_client() -> LLMClient:
    """Get or create LLM client instance."""
    global _llm_client
    if _llm_client is None:
        _llm_client = LLMClient()
    return _llm_client
