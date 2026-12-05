from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Protocol
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload

from app.infrastructure.storage.local import LocalStorage
from app.modules.documents.models import Document
from app.modules.ingestion.chunking.chunker import Chunk, Chunker
from app.modules.ingestion.loaders.registry import LoaderRegistry
from app.modules.ingestion.models import IngestionJob, IngestionJobStatus


class ChunkSink(Protocol):
    async def replace_chunks(self, document: Document, chunks: list[Chunk]) -> None:
        """Persist or index the complete chunk set for a document idempotently."""


class NullChunkSink:
    async def replace_chunks(self, document: Document, chunks: list[Chunk]) -> None:
        return None


@dataclass(frozen=True, slots=True)
class WorkerResult:
    job_id: UUID
    status: IngestionJobStatus
    attempts: int
    chunk_count: int = 0


class IngestionWorker:
    def __init__(
        self,
        storage: LocalStorage,
        *,
        loader_registry: LoaderRegistry | None = None,
        chunker: Chunker | None = None,
        chunk_sink: ChunkSink | None = None,
        max_attempts: int = 3,
        on_chunks: Callable[[Document, list[Chunk]], Awaitable[None]] | None = None,
    ) -> None:
        if max_attempts < 1:
            raise ValueError("max_attempts must be positive")
        self.storage = storage
        self.loader_registry = loader_registry or LoaderRegistry()
        self.chunker = chunker or Chunker()
        self.chunk_sink = chunk_sink or NullChunkSink()
        self.max_attempts = max_attempts
        self.on_chunks = on_chunks

    async def process_next(self, session: AsyncSession) -> WorkerResult | None:
        """Claim and process one pending job; return None when the queue is empty."""

        job = await session.scalar(
            select(IngestionJob)
            .options(selectinload(IngestionJob.document))
            .where(
                IngestionJob.status == IngestionJobStatus.PENDING,
                IngestionJob.attempts < self.max_attempts,
            )
            .order_by(IngestionJob.created_at, IngestionJob.id)
            .with_for_update(skip_locked=True)
        )
        if job is None:
            return None
        job_id = job.id

        job.status = IngestionJobStatus.PROCESSING
        job.attempts += 1
        job.started_at = datetime.now(UTC)
        job.error_message = None
        job.progress_percent = 5
        job.document.status = IngestionJobStatus.PROCESSING
        await session.commit()

        try:
            content = await self.storage.get(job.document.storage_key)
            loader = self.loader_registry.for_filename(job.document.filename)
            pages = loader.load(content)
            job.progress_percent = 25
            await session.commit()
            chunks = self.chunker.chunk(
                pages,
                document_id=job.document.id,
                workspace_id=job.document.workspace_id,
                filename=job.document.filename,
            )
            job.progress_percent = 45
            await session.commit()
            job.progress_percent = 60
            await session.commit()
            await self.chunk_sink.replace_chunks(job.document, chunks)
            job.progress_percent = 90
            await session.commit()
            if self.on_chunks is not None:
                await self.on_chunks(job.document, chunks)
        except Exception as exc:
            await session.rollback()
            return await self._record_failure(session, job_id, str(exc))

        job.status = IngestionJobStatus.COMPLETED
        job.progress_percent = 100
        job.completed_at = datetime.now(UTC)
        job.document.status = IngestionJobStatus.COMPLETED
        await session.commit()
        return WorkerResult(job.id, IngestionJobStatus.COMPLETED, job.attempts, len(chunks))

    async def _record_failure(
        self, session: AsyncSession, job_id: UUID, error_message: str
    ) -> WorkerResult:
        job = await session.scalar(
            select(IngestionJob)
            .options(joinedload(IngestionJob.document))
            .where(IngestionJob.id == job_id)
        )
        if job is None:
            raise RuntimeError(f"Ingestion job {job_id} disappeared while recording failure")
        terminal = job.attempts >= self.max_attempts
        job.status = IngestionJobStatus.FAILED if terminal else IngestionJobStatus.PENDING
        job.progress_percent = job.progress_percent if terminal else 0
        job.document.status = "failed" if terminal else "pending"
        job.error_message = error_message[:2000]
        await session.commit()
        return WorkerResult(job.id, IngestionJobStatus(job.status), job.attempts)


async def process_pending_job(
    session: AsyncSession,
    storage: LocalStorage,
    *,
    max_attempts: int = 3,
    chunk_size: int = 1000,
    chunk_overlap: int = 150,
    chunk_sink: ChunkSink | None = None,
) -> WorkerResult | None:
    """Convenience entry point for a worker process or scheduled task."""

    worker = IngestionWorker(
        storage,
        chunker=Chunker(chunk_size, chunk_overlap),
        chunk_sink=chunk_sink,
        max_attempts=max_attempts,
    )
    return await worker.process_next(session)


async def reset_processing_jobs(session: AsyncSession) -> int:
    """Return interrupted jobs to the queue after a worker restart."""

    result = await session.execute(
        update(IngestionJob)
        .where(IngestionJob.status == IngestionJobStatus.PROCESSING)
        .values(status=IngestionJobStatus.PENDING, progress_percent=0)
    )
    await session.commit()
    return result.rowcount
