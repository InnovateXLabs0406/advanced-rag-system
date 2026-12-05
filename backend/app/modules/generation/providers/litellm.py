from __future__ import annotations

import importlib

from app.core.config import Settings
from app.modules.retrieval.schemas import SearchResult


class LiteLLMGenerationProvider:
    """Generate grounded answers through any LiteLLM-supported chat model."""

    name = "litellm"

    def __init__(self, settings: Settings) -> None:
        if not settings.llm_model:
            raise ValueError("An LLM model is required for the LiteLLM provider")
        self.model = settings.llm_model
        self.api_key = (
            settings.litellm_api_key.get_secret_value() if settings.litellm_api_key else None
        )
        self.api_base = settings.litellm_api_base
        self.timeout = settings.litellm_timeout
        self.max_tokens = settings.llm_max_tokens
        self.temperature = settings.llm_temperature

    async def generate(self, question: str, results: list[SearchResult]) -> str:
        litellm = importlib.import_module("litellm")
        context = "\n\n".join(
            f"[{index + 1}] {result.content.strip()}"
            for index, result in enumerate(results)
            if result.content.strip()
        )
        if not context:
            context = "No indexed context was found."
        messages = [
            {
                "role": "system",
                "content": (
                    "You answer questions using only the provided workspace context. "
                    "If the context does not contain the answer, say so clearly. "
                    "Do not invent citations or facts."
                ),
            },
            {
                "role": "user",
                "content": f"Workspace context:\n{context}\n\nQuestion: {question}",
            },
        ]
        kwargs: dict[str, object] = {
            "timeout": self.timeout,
            "num_retries": 0,
            "max_tokens": self.max_tokens,
            "temperature": self.temperature,
        }
        if self.api_key:
            kwargs["api_key"] = self.api_key
        if self.api_base:
            kwargs["api_base"] = self.api_base
        response = await litellm.acompletion(model=self.model, messages=messages, **kwargs)
        return _extract_content(response)


def _extract_content(response: object) -> str:
    choices = getattr(response, "choices", None)
    if choices is None and isinstance(response, dict):
        choices = response.get("choices")
    if not choices:
        raise ValueError("LiteLLM returned no completion choices")
    message = getattr(choices[0], "message", None)
    if message is None and isinstance(choices[0], dict):
        message = choices[0].get("message")
    content = getattr(message, "content", None)
    if content is None and isinstance(message, dict):
        content = message.get("content")
    if not isinstance(content, str) or not content.strip():
        raise ValueError("LiteLLM returned empty completion content")
    return content.strip()
