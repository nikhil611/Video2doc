import httpx

from app.config import settings
from app.services.doc_generation.base import DocLLMProvider

GROQ_CHAT_URL = "https://api.groq.com/openai/v1/chat/completions"


class GroqLLMProvider(DocLLMProvider):
    """Calls Groq's OpenAI-compatible chat completions endpoint over HTTP.

    Falls back to DOC_LLM_FALLBACK_MODEL if the primary model request fails
    (e.g. rate limited or temporarily unavailable).
    """

    def __init__(self) -> None:
        if not settings.GROQ_API_KEY:
            raise RuntimeError("GROQ_API_KEY is not set. Add it to your .env file.")
        self.api_key = settings.GROQ_API_KEY
        self.model = settings.DOC_LLM_MODEL
        self.fallback_model = settings.DOC_LLM_FALLBACK_MODEL

    async def complete(self, system_prompt: str, user_prompt: str) -> str:
        try:
            return await self._call(self.model, system_prompt, user_prompt)
        except RuntimeError as primary_error:
            if not self.fallback_model or self.fallback_model == self.model:
                raise
            try:
                return await self._call(self.fallback_model, system_prompt, user_prompt)
            except RuntimeError as fallback_error:
                raise RuntimeError(
                    f"Primary model '{self.model}' failed ({primary_error}); "
                    f"fallback model '{self.fallback_model}' also failed ({fallback_error})"
                ) from fallback_error

    async def _call(self, model: str, system_prompt: str, user_prompt: str) -> str:
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                GROQ_CHAT_URL,
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "temperature": 0.3,
                },
            )
        if response.status_code != 200:
            raise RuntimeError(f"Groq chat completion failed ({response.status_code}): {response.text}")

        payload = response.json()
        try:
            return payload["choices"][0]["message"]["content"].strip()
        except (KeyError, IndexError) as exc:
            raise RuntimeError(f"Unexpected Groq response shape: {payload}") from exc
