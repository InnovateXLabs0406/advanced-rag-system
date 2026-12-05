from __future__ import annotations

import importlib

from app.core.config import Settings


class LiteLLMEmbeddingProvider:
    """LiteLLM-backed embeddings with lazy SDK import and secret-safe config."""

    name = "litellm"

    def __init__(self, settings: Settings) -> None:
        if not settings.embedding_model:
            raise ValueError("An embedding model is required for the LiteLLM provider")
        self.model = settings.embedding_model
        self.api_key = (
            settings.litellm_api_key.get_secret_value() if settings.litellm_api_key else None
        )
        self.api_base = settings.litellm_api_base
        self.timeout = settings.litellm_timeout
        self.dimension = 0

    def embed(self, text: str) -> list[float]:
        raise RuntimeError("Use aembed() from the async application path")

    async def aembed(self, text: str) -> list[float]:
        litellm = importlib.import_module("litellm")
        kwargs = self._request_kwargs()
        response = await litellm.aembedding(model=self.model, input=[text], **kwargs)
        vector = _extract_embedding(response)
        if not self.dimension:
            self.dimension = len(vector)
        return vector

    def _request_kwargs(self) -> dict[str, object]:
        kwargs: dict[str, object] = {"timeout": self.timeout, "num_retries": 0}
        if self.api_key:
            kwargs["api_key"] = self.api_key
        if self.api_base:
            kwargs["api_base"] = self.api_base
        return kwargs


def _extract_embedding(response: object) -> list[float]:
    data = getattr(response, "data", None)
    if data is None and isinstance(response, dict):
        data = response.get("data")
    if not data:
        raise ValueError("LiteLLM returned no embedding data")
    first = data[0]
    embedding = getattr(first, "embedding", None)
    if embedding is None and isinstance(first, dict):
        embedding = first.get("embedding")
    if not embedding:
        raise ValueError("LiteLLM returned an empty embedding")
    return [float(value) for value in embedding]
