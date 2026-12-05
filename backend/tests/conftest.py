import os

import pytest

from app.core.config import get_settings


@pytest.fixture(scope="session", autouse=True)
def disable_external_ai_providers():
    """Keep the test suite deterministic even when a developer has local AI keys."""

    original_llm = os.environ.get("RAG_LLM_MODEL")
    original_embedding = os.environ.get("RAG_EMBEDDING_MODEL")
    os.environ["RAG_LLM_MODEL"] = ""
    os.environ["RAG_EMBEDDING_MODEL"] = ""
    get_settings.cache_clear()
    yield
    if original_llm is None:
        os.environ.pop("RAG_LLM_MODEL", None)
    else:
        os.environ["RAG_LLM_MODEL"] = original_llm
    if original_embedding is None:
        os.environ.pop("RAG_EMBEDDING_MODEL", None)
    else:
        os.environ["RAG_EMBEDDING_MODEL"] = original_embedding
    get_settings.cache_clear()
