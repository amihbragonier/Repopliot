"""Base LLM interface."""

from abc import ABC, abstractmethod
from typing import Any, Optional

from pydantic import BaseModel


class LLMResponse(BaseModel):
    """Standardized LLM response."""

    content: str
    model: str
    provider: str
    usage: dict[str, int] = {}  # prompt_tokens, completion_tokens, total_tokens
    metadata: dict[str, Any] = {}


class BaseLLM(ABC):
    """Abstract base class for LLM providers."""

    @abstractmethod
    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.1,
        max_tokens: int = 4096,
        **kwargs,
    ) -> LLMResponse:
        """Generate a response from the LLM."""
        pass

    @abstractmethod
    async def generate_with_context(
        self,
        messages: list[dict[str, str]],
        system_prompt: Optional[str] = None,
        temperature: float = 0.1,
        max_tokens: int = 4096,
        **kwargs,
    ) -> LLMResponse:
        """Generate a response with conversation context."""
        pass

    @abstractmethod
    async def analyze_code(
        self,
        code: str,
        instruction: str,
        context: Optional[str] = None,
        **kwargs,
    ) -> LLMResponse:
        """Analyze code with specific instruction."""
        pass
