from uuid import UUID

from pydantic import BaseModel, Field

from app.modules.retrieval.schemas import SearchResult


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4_000)
    top_k: int = Field(default=5, ge=1, le=20)


class Citation(BaseModel):
    chunk_id: UUID | str | None = None
    document_id: UUID | str | None = None
    filename: str | None = None
    metadata: dict[str, object] = Field(default_factory=dict)


class ChatResponse(BaseModel):
    question: str
    answer: str
    citations: list[Citation]
    retrieval_provider: str
    degraded: bool = False


def citations_from_results(results: list[SearchResult]) -> list[Citation]:
    return [
        Citation(
            chunk_id=result.chunk_id,
            document_id=result.document_id,
            filename=result.filename,
            metadata=result.metadata,
        )
        for result in results
    ]

