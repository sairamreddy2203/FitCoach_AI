"""Base agent class for all FitCoach agents."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional
import uuid

import structlog

from fitcoach.core.llm_client import LLMClient, get_llm_client
from fitcoach.models.user import UserProfile

logger = structlog.get_logger(__name__)


@dataclass
class AgentContext:
    """Context passed between agents during orchestration."""

    user_profile: UserProfile
    request_type: str  # "generate", "modify", "analyze"
    session_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = field(default_factory=datetime.utcnow)
    previous_outputs: dict = field(default_factory=dict)
    metadata: dict = field(default_factory=dict)

    def add_output(self, agent_name: str, output: Any):
        """Add output from an agent to the context."""
        self.previous_outputs[agent_name] = {
            "output": output,
            "timestamp": datetime.utcnow().isoformat(),
        }

    def get_output(self, agent_name: str) -> Optional[Any]:
        """Get output from a previous agent."""
        if agent_name in self.previous_outputs:
            return self.previous_outputs[agent_name]["output"]
        return None


@dataclass
class AgentResponse:
    """Standard response from an agent."""

    success: bool
    data: Any
    agent_name: str
    confidence: float = 1.0
    errors: list = field(default_factory=list)
    warnings: list = field(default_factory=list)
    processing_time_ms: float = 0.0

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "success": self.success,
            "data": self.data,
            "agent_name": self.agent_name,
            "confidence": self.confidence,
            "errors": self.errors,
            "warnings": self.warnings,
            "processing_time_ms": self.processing_time_ms,
        }


class BaseAgent(ABC):
    """Abstract base class for all FitCoach agents."""

    def __init__(
        self,
        name: str,
        llm_client: Optional[LLMClient] = None,
    ):
        self.name = name
        self.llm_client = llm_client or get_llm_client()
        self.logger = structlog.get_logger(f"agent.{name}")

    @abstractmethod
    def get_system_prompt(self, context: AgentContext) -> str:
        """Generate the system prompt for this agent."""
        pass

    @abstractmethod
    def get_user_prompt(self, context: AgentContext, **kwargs) -> str:
        """Generate the user prompt for this agent."""
        pass

    @abstractmethod
    def process(self, context: AgentContext, **kwargs) -> AgentResponse:
        """Process the request and return a response."""
        pass

    def validate_input(self, context: AgentContext, **kwargs) -> tuple[bool, list[str]]:
        """Validate input before processing. Override in subclasses."""
        errors = []
        if context.user_profile is None:
            errors.append("User profile is required")
        return len(errors) == 0, errors

    def format_output(self, raw_output: dict) -> Any:
        """Format the raw LLM output. Override in subclasses for custom formatting."""
        return raw_output

    def _call_llm(
        self,
        context: AgentContext,
        user_prompt: str,
        **kwargs,
    ) -> dict:
        """Call the LLM with retry logic."""
        start_time = datetime.utcnow()

        system_prompt = self.get_system_prompt(context)
        response = self.llm_client.generate(system_prompt, user_prompt)

        elapsed = (datetime.utcnow() - start_time).total_seconds() * 1000
        self.logger.info(
            "LLM call completed",
            agent=self.name,
            processing_time_ms=elapsed,
        )

        return response

    def _create_success_response(
        self,
        data: Any,
        confidence: float = 1.0,
        warnings: list = None,
        processing_time_ms: float = 0.0,
    ) -> AgentResponse:
        """Create a successful response."""
        return AgentResponse(
            success=True,
            data=data,
            agent_name=self.name,
            confidence=confidence,
            warnings=warnings or [],
            processing_time_ms=processing_time_ms,
        )

    def _create_error_response(
        self,
        errors: list,
        data: Any = None,
    ) -> AgentResponse:
        """Create an error response."""
        return AgentResponse(
            success=False,
            data=data,
            agent_name=self.name,
            confidence=0.0,
            errors=errors,
        )

    def _format_injuries_list(self, user: UserProfile) -> str:
        """Format user injuries for prompt."""
        if not user.fitness_data.injuries:
            return "None reported"

        injuries = []
        for inj in user.fitness_data.injuries:
            injuries.append(f"- {inj.body_part} ({inj.severity.value})")
            if inj.notes:
                injuries.append(f"  Note: {inj.notes}")
        return "\n".join(injuries)

    def _format_equipment_list(self, user: UserProfile) -> str:
        """Format available equipment for prompt."""
        equipment = user.preferences.equipment_available
        if not equipment:
            return "Bodyweight only"
        return ", ".join(e.value for e in equipment)
