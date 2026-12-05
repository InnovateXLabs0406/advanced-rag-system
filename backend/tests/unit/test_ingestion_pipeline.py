import io
from uuid import uuid4

import pytest
from docx import Document as DocxDocument
from pypdf import PdfWriter
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.infrastructure.database import models as _models  # noqa: F401
from app.infrastructure.database.base import Base
from app.infrastructure.storage.local import LocalStorage
from app.modules.documents.models import Document
from app.modules.ingestion.chunking.chunker import Chunker
from app.modules.ingestion.loaders.builtin import CsvLoader, DocxLoader, PdfLoader, TextLoader
from app.modules.ingestion.loaders.registry import LoaderRegistry
from app.modules.ingestion.models import IngestionJob, IngestionJobStatus
from app.modules.ingestion.parsers.cleaning import clean_text
from app.modules.ingestion.worker import IngestionWorker
from app.modules.workspaces.models import Workspace


def test_loaders_extract_initial_formats() -> None:
    assert TextLoader().load(b" hello\n\nworld ")[0].content.startswith(" hello")
    assert CsvLoader().load(b"name,role\nAda,Engineer")[0].content == "name | role\nAda | Engineer"

    docx = DocxDocument()
    docx.add_paragraph("DOCX content")
    docx_buffer = io.BytesIO()
    docx.save(docx_buffer)
    assert DocxLoader().load(docx_buffer.getvalue())[0].content == "DOCX content"

    pdf_buffer = io.BytesIO()
    writer = PdfWriter()
    writer.add_blank_page(width=72, height=72)
    writer.write(pdf_buffer)
    pdf_pages = PdfLoader().load(pdf_buffer.getvalue())
    assert len(pdf_pages) == 1
    assert pdf_pages[0].page_number == 1


def test_cleaning_and_chunking_include_source_metadata() -> None:
    cleaned = clean_text("  A\t  B\r\n\r\n\r\nC  ")
    assert cleaned == "A B\n\nC"

    from app.modules.ingestion.loaders.types import LoadedPage

    chunks = Chunker(chunk_size=12, chunk_overlap=3).chunk(
        [LoadedPage("one two three four", page_number=4)],
        document_id=uuid4(),
        workspace_id=uuid4(),
        filename="notes.txt",
    )
    assert len(chunks) > 1
    assert chunks[0].metadata["filename"] == "notes.txt"
    assert chunks[0].metadata["page_number"] == 4
    assert chunks[0].metadata["chunk_index"] == 0


@pytest.mark.asyncio
async def test_worker_completes_job_and_sink_receives_chunks(tmp_path) -> None:
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    workspace_id = uuid4()
    workspace = Workspace(id=workspace_id, name="Test", slug="test")
    document = Document(
        workspace_id=workspace_id,
        owner_id=uuid4(),
        filename="notes.txt",
        content_type="text/plain",
        storage_key="docs/notes.txt",
        size_bytes=24,
        status="pending",
    )
    job = IngestionJob(document=document, workspace_id=workspace_id)
    storage = LocalStorage(tmp_path)
    await storage.put(document.storage_key, b"alpha beta gamma delta")

    class CaptureSink:
        def __init__(self) -> None:
            self.chunks = []

        async def replace_chunks(self, _document: Document, chunks) -> None:
            self.chunks = chunks

    sink = CaptureSink()
    async with session_factory() as session:
        session.add_all([workspace, document, job])
        await session.commit()
        worker = IngestionWorker(storage, chunker=Chunker(10, 2), chunk_sink=sink)
        result = await worker.process_next(session)

    assert result is not None
    assert result.status is IngestionJobStatus.COMPLETED
    assert result.attempts == 1
    assert sink.chunks

    async with session_factory() as session:
        stored_job = await session.get(IngestionJob, job.id)
        stored_document = await session.get(Document, document.id)
        assert stored_job.status == IngestionJobStatus.COMPLETED
        assert stored_document.status == "completed"
    await engine.dispose()


@pytest.mark.asyncio
async def test_worker_retries_then_marks_terminal_failure(tmp_path) -> None:
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    workspace_id = uuid4()
    workspace = Workspace(id=workspace_id, name="Retry", slug="retry")
    document = Document(
        workspace_id=workspace_id,
        owner_id=uuid4(),
        filename="missing.txt",
        content_type="text/plain",
        storage_key="docs/missing.txt",
        size_bytes=1,
        status="pending",
    )
    job = IngestionJob(document=document, workspace_id=workspace_id)
    async with session_factory() as session:
        session.add_all([workspace, document, job])
        await session.commit()
        worker = IngestionWorker(LocalStorage(tmp_path), max_attempts=2)
        first = await worker.process_next(session)
        second = await worker.process_next(session)

    assert first is not None and first.status is IngestionJobStatus.PENDING
    assert second is not None and second.status is IngestionJobStatus.FAILED
    assert second.attempts == 2
    assert first.job_id == second.job_id
    await engine.dispose()


def test_loader_registry_selects_by_extension() -> None:
    registry = LoaderRegistry()
    assert isinstance(registry.for_filename("file.TXT"), TextLoader)
    with pytest.raises(ValueError):
        registry.for_filename("file.exe")
