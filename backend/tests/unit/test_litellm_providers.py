import sys
from types import SimpleNamespace

import pytest

from app.core.config import Settings
from app.modules.embeddings.providers.litellm import LiteLLMEmbeddingProvider
from app.modules.generation.providers.litellm import LiteLLMGenerationProvider
from app.modules.retrieval.schemas import SearchResult


def test_litellm_embedding_adapter_uses_async_sdk(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: dict[str, object] = {}

    async def aembedding(**kwargs: object) -> object:
        calls.update(kwargs)
        return SimpleNamespace(data=[SimpleNamespace(embedding=[0.1, 0.2])])

    monkeypatch.setitem(sys.modules, "litellm", SimpleNamespace(aembedding=aembedding))
    settings = Settings(embedding_model="openai/text-embedding-3-small", litellm_api_key="secret")

    vector = __import__("asyncio").run(LiteLLMEmbeddingProvider(settings).aembed("hello"))

    assert vector == [0.1, 0.2]
    assert calls["model"] == "openai/text-embedding-3-small"
    assert calls["api_key"] == "secret"


def test_litellm_generation_adapter_returns_completion_text(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: dict[str, object] = {}

    async def acompletion(**kwargs: object) -> object:
        calls.update(kwargs)
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="Grounded answer"))]
        )

    monkeypatch.setitem(sys.modules, "litellm", SimpleNamespace(acompletion=acompletion))
    settings = Settings(llm_model="openai/gpt-4o-mini", litellm_api_key="secret")
    results = [SearchResult(content="Source context", filename="notes.txt")]

    answer = __import__("asyncio").run(
        LiteLLMGenerationProvider(settings).generate("What is this?", results)
    )

    assert answer == "Grounded answer"
    assert calls["model"] == "openai/gpt-4o-mini"
    assert calls["messages"]
