from app.config import settings
from app.services.doc_generation.base import DocLLMProvider


def get_doc_llm_provider() -> DocLLMProvider:
    provider = settings.DOC_LLM_PROVIDER.lower()
    if provider == "groq":
        from app.services.doc_generation.groq_llm import GroqLLMProvider

        return GroqLLMProvider()
    raise ValueError(f"Unknown DOC_LLM_PROVIDER: {provider}")
