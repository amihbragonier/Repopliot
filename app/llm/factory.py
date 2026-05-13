"""LLM factory for provider selection."""

from app.config import settings, LLMProvider
from app.llm.base import BaseLLM
from app.llm.claude import ClaudeLLM
from app.llm.openai_llm import OpenAILLM


def get_llm(provider: LLMProvider = None) -> BaseLLM:
    """Get LLM instance based on provider.

    Args:
        provider: LLM provider to use. Defaults to configured default.

    Returns:
        BaseLLM implementation instance.
    """
    provider = provider or settings.default_llm_provider

    if provider == LLMProvider.CLAUDE:
        if not settings.claude_api_key:
            raise ValueError("CLAUDE_API_KEY not configured")
        return ClaudeLLM(
            api_key=settings.claude_api_key,
            model=settings.claude_model,
        )
    elif provider == LLMProvider.OPENAI:
        if not settings.openai_api_key:
            raise ValueError("OPENAI_API_KEY not configured")
        return OpenAILLM(
            api_key=settings.openai_api_key,
            model=settings.openai_model,
        )
    else:
        raise ValueError(f"Unknown LLM provider: {provider}")
