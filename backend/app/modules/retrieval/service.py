from __future__ import annotations

import asyncio
import hashlib
import math
import re
from dataclasses import dataclass
from typing import Any, Protocol
from uuid import UUID

from opensearchpy import OpenSearch
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.ingestion.models import DocumentChunk
from app.modules.retrieval.schemas import SearchResult

TOKEN_RE = re.compile(r"[\w]+", re.UNICODE)
DEFAULT_INDEX = "rag-chunks-v1"
EMBEDDING_DIMENSION = 32


class EmbeddingProvider(Protocol):
    name: str
    dimension: int

    def embed(self, text: str) -> list[float]: ...


@dataclass(frozen=True)
class DeterministicEmbeddingProvider:
    """Small, dependency-free embedding provider for local development/tests."""

    name: str = "deterministic-local"
    dimension: int = EMBEDDING_DIMENSION

    def embed(self, text: str) -> list[float]:
        vector = [0.0] * self.dimension
        tokens = TOKEN_RE.findall(text.lower())
        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "big") % self.dimension
            sign = 1.0 if digest[4] & 1 else -1.0
            vector[index] += sign
        norm = math.sqrt(sum(value * value for value in vector))
        return [value / norm for value in vector] if norm else vector


def _result_from_hit(hit: dict[str, Any]) -> SearchResult:
    source = hit.get("_source") or {}
    metadata = source.get("metadata") or {}
    return SearchResult(
        chunk_id=source.get("chunk_id") or hit.get("_id"),
        document_id=source.get("document_id"),
        content=str(source.get("content") or ""),
        score=float(hit.get("_score") or 0.0),
        filename=source.get("filename") or metadata.get("filename"),
        metadata=metadata,
    )


async def search_workspace(
    client: OpenSearch | None,
    settings: Settings,
    workspace_id: UUID,
    request_query: str,
    top_k: int,
    embedding_provider: EmbeddingProvider | None = None,
    session: AsyncSession | None = None,
) -> tuple[list[SearchResult], str, bool]:
    """Search authorized workspace chunks, degrading safely when search is unavailable."""

    if client is None:
        if session is None:
            return [], "deterministic-local-fallback", True
        return await _search_postgres(session, workspace_id, request_query, top_k)

    provider = embedding_provider or DeterministicEmbeddingProvider()
    provider_degraded = False
    try:
        vector = await _embed(provider, request_query)
    except Exception:
        provider = DeterministicEmbeddingProvider()
        vector = provider.embed(request_query)
        provider_degraded = True
    index = getattr(settings, "opensearch_index", DEFAULT_INDEX)
    workspace_filter = {"term": {"workspace_id": str(workspace_id)}}

    def do_search() -> dict[str, Any]:
        knn_body = {
            "size": top_k,
            "query": {
                "knn": {
                    "embedding": {
                        "vector": vector,
                        "k": top_k,
                        "filter": workspace_filter,
                    }
                }
            },
        }
        try:
            return client.search(index=index, body=knn_body)
        except Exception:
            # Older OpenSearch mappings may not support filtered KNN syntax.
            lexical_body = {
                "size": top_k,
                "query": {
                    "bool": {
                        "filter": [workspace_filter],
                        "must": [{"match": {"content": request_query}}],
                    }
                },
            }
            return client.search(index=index, body=lexical_body)

    try:
        response = await asyncio.to_thread(do_search)
        hits = (response.get("hits") or {}).get("hits") or []
        return [_result_from_hit(hit) for hit in hits], provider.name, provider_degraded
    except Exception:
        if session is not None:
            return await _search_postgres(session, workspace_id, request_query, top_k)
        return [], "deterministic-local-fallback", True


async def _search_postgres(
    session: AsyncSession, workspace_id: UUID, request_query: str, top_k: int
) -> tuple[list[SearchResult], str, bool]:
    result = await session.scalars(
        select(DocumentChunk)
        .where(
            DocumentChunk.workspace_id == workspace_id,
            DocumentChunk.content.ilike(f"%{request_query}%"),
        )
        .order_by(DocumentChunk.chunk_index)
        .limit(top_k)
    )
    return [
        SearchResult(
            chunk_id=chunk.id,
            document_id=chunk.document_id,
            content=chunk.content,
            score=1.0,
            filename=str(chunk.chunk_metadata.get("filename", "")) or None,
            metadata=chunk.chunk_metadata,
        )
        for chunk in result
    ], "postgresql-lexical-fallback", True


async def _embed(provider: EmbeddingProvider, text: str) -> list[float]:
    aembed = getattr(provider, "aembed", None)
    if aembed is not None:
        return await aembed(text)
    return provider.embed(text)
