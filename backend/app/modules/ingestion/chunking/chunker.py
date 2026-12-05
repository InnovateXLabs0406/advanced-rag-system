from dataclasses import dataclass
from uuid import UUID

from app.modules.ingestion.loaders.types import LoadedPage
from app.modules.ingestion.parsers.cleaning import clean_text


@dataclass(frozen=True, slots=True)
class Chunk:
    content: str
    chunk_index: int
    metadata: dict[str, str | int | float | bool]


class Chunker:
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 150) -> None:
        if chunk_size <= 0:
            raise ValueError("chunk_size must be positive")
        if chunk_overlap < 0 or chunk_overlap >= chunk_size:
            raise ValueError("chunk_overlap must be between zero and chunk_size")
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def chunk(
        self,
        pages: list[LoadedPage],
        *,
        document_id: UUID,
        workspace_id: UUID,
        filename: str,
    ) -> list[Chunk]:
        chunks: list[Chunk] = []
        for page in pages:
            text = clean_text(page.content)
            start = 0
            while start < len(text):
                end = min(start + self.chunk_size, len(text))
                if end < len(text):
                    boundary = text.rfind(" ", start, end)
                    if boundary > start:
                        end = boundary
                content = text[start:end].strip()
                if content:
                    metadata: dict[str, str | int | float | bool] = {
                        "document_id": str(document_id),
                        "workspace_id": str(workspace_id),
                        "filename": filename,
                        "chunk_index": len(chunks),
                    }
                    if page.page_number is not None:
                        metadata["page_number"] = page.page_number
                    metadata.update(page.metadata)
                    chunks.append(
                        Chunk(content=content, chunk_index=len(chunks), metadata=metadata)
                    )
                if end >= len(text):
                    break
                next_start = max(end - self.chunk_overlap, start + 1)
                start = next_start
        return chunks
