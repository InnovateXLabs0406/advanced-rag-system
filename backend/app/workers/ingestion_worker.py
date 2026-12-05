import asyncio
import logging

from app.core.config import get_settings
from app.infrastructure.database import models as _database_models  # noqa: F401
from app.infrastructure.database.session import create_engine, create_session_factory
from app.infrastructure.opensearch.chunks import ChunkIndex
from app.infrastructure.opensearch.client import create_client
from app.infrastructure.storage.local import LocalStorage
from app.modules.embeddings.service import create_embedding_provider
from app.modules.ingestion.worker import process_pending_job, reset_processing_jobs

logger = logging.getLogger(__name__)


async def run() -> None:
    settings = get_settings()
    engine = create_engine(settings)
    session_factory = create_session_factory(engine)
    storage = LocalStorage(settings.storage_path)
    client = create_client(settings)
    embedding_provider = create_embedding_provider(settings)
    try:
        async with session_factory() as session:
            recovered = await reset_processing_jobs(session)
            if recovered:
                logger.info("Recovered %s interrupted ingestion jobs", recovered)
        while True:
            async with session_factory() as session:
                sink = ChunkIndex(
                    session,
                    client,
                    settings.opensearch_index,
                    embedding_provider,
                )
                result = await process_pending_job(
                    session,
                    storage,
                    max_attempts=settings.ingestion_max_attempts,
                    chunk_size=settings.ingestion_chunk_size,
                    chunk_overlap=settings.ingestion_chunk_overlap,
                    chunk_sink=sink,
                )
            if result is None:
                await asyncio.sleep(2)
            else:
                logger.info(
                    "Processed ingestion job %s with status=%s chunks=%s attempts=%s",
                    result.job_id,
                    result.status,
                    result.chunk_count,
                    result.attempts,
                )
    finally:
        client.close()
        await engine.dispose()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(run())
