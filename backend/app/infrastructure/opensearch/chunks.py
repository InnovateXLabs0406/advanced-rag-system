from __future__ import annotations

import asyncio
from typing import Any

from opensearchpy import OpenSearch
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.documents.models import Document
from app.modules.embeddings.interfaces import EmbeddingProvider
from app.modules.ingestion.chunking.chunker import Chunk
from app.modules.ingestion.models import DocumentChunk
from app.modules.retrieval.service import DeterministicEmbeddingProvider


class ChunkIndex:
    """Persist chunks in PostgreSQL and mirror them into the OpenSearch index."""

    def __init__(
        self,
        session: AsyncSession,
        client: OpenSearch | None,
        index_name: str = "rag-chunks-v1",
        embedding_provider: EmbeddingProvider | None = None,
    ) -> None:
        """Initialize the chunk index with persistence and embedding dependencies."""
        self.session = session
        self.client = client
        self.index_name = index_name
        self.embedding_provider = embedding_provider or DeterministicEmbeddingProvider()

    async def replace_chunks(self, document: Document, chunks: list[Chunk]) -> None:
        """Replace a document's database chunks and mirror the new chunks to OpenSearch."""
        await self.session.execute(
            delete(DocumentChunk).where(DocumentChunk.document_id == document.id)
        )
        records: list[DocumentChunk] = []
        actions: list[dict[str, Any]] = []
        for chunk in chunks:
            embedding = await _embed(self.embedding_provider, chunk.content)
            records.append(
                DocumentChunk(
                    document_id=document.id,
                    workspace_id=document.workspace_id,
                    chunk_index=chunk.chunk_index,
                    content=chunk.content,
                    chunk_metadata=chunk.metadata,
                    embedding=embedding,
                )
            )
            actions.append(
                {
                    "_index": self.index_name,
                    "_id": f"{document.id}:{chunk.chunk_index}",
                    "_source": {
                        "chunk_id": f"{document.id}:{chunk.chunk_index}",
                        "document_id": str(document.id),
                        "workspace_id": str(document.workspace_id),
                        "content": chunk.content,
                        "filename": document.filename,
                        "metadata": chunk.metadata,
                        "embedding": embedding,
                    },
                }
            )
        self.session.add_all(records)
        await self.session.flush()
        if self.client is not None and actions:
            await asyncio.to_thread(self._index_actions, actions)

    def _index_actions(self, actions: list[dict[str, Any]]) -> None:
        """Ensure the OpenSearch index exists, then index each prepared chunk action."""
        self._ensure_index()
        for action in actions:
            self.client.index(
                index=action["_index"],
                id=action["_id"],
                body=action["_source"],
                refresh=True,
            )

    def _ensure_index(self) -> None:
        """Create the configured OpenSearch index with the chunk and vector mappings."""
        if self.client is None or self.client.indices.exists(index=self.index_name):
            return
        self.client.indices.create(
            index=self.index_name,
            body={
                "settings": {"index": {"knn": True}},
                "mappings": {
                    "properties": {
                        "chunk_id": {"type": "keyword"},
                        "document_id": {"type": "keyword"},
                        "workspace_id": {"type": "keyword"},
                        "content": {"type": "text"},
                        "filename": {"type": "keyword"},
                        "metadata": {"type": "object"},
                        "embedding": {
                            "type": "knn_vector",
                            "dimension": self.embedding_provider.dimension,
                            "method": {
                                "name": "hnsw",
                                "engine": "lucene",
                                "space_type": "cosinesimil",
                            },
                        },
                    }
                },
            },
        )


async def _embed(provider: EmbeddingProvider, text: str) -> list[float]:
    """Generate an embedding using the provider's async method when available."""
    if hasattr(provider, "aembed"):
        return await provider.aembed(text)
    return provider.embed(text)
