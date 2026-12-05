from app.core.config import Settings
from app.modules.embeddings.providers.litellm import LiteLLMEmbeddingProvider
from app.modules.retrieval.service import DeterministicEmbeddingProvider


def create_embedding_provider(settings: Settings):
    """Select LiteLLM when configured, otherwise retain the local fallback."""

    if settings.embedding_model:
        return LiteLLMEmbeddingProvider(settings)
    return DeterministicEmbeddingProvider()
