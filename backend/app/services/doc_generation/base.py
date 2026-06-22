from abc import ABC, abstractmethod


class DocLLMProvider(ABC):
    """Adapter interface for the text-generation LLM that powers extraction + doc writing."""

    @abstractmethod
    async def complete(self, system_prompt: str, user_prompt: str) -> str:
        """Send a single chat completion request and return the raw text response."""
        raise NotImplementedError
