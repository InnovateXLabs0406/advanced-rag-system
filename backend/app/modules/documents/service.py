from pathlib import PurePath
from uuid import UUID, uuid4

from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.infrastructure.storage.local import LocalStorage
from app.modules.documents.models import Document
from app.modules.documents.schemas import DocumentUpdateRequest
from app.modules.ingestion.models import IngestionJob, IngestionJobStatus

CONTENT_TYPES_BY_EXTENSION = {
    ".csv": {"text/csv", "application/csv", "text/plain"},
    ".docx": {
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    },
    ".pdf": {"application/pdf"},
    ".txt": {"text/plain"},
}


class UnsupportedDocumentError(Exception):
    """Raised when an uploaded document type is not supported."""


class DocumentTooLargeError(Exception):
    """Raised when an uploaded document exceeds the configured size limit."""


class EmptyDocumentError(Exception):
    """Raised when an uploaded document has no content."""


class InvalidDocumentFilenameError(Exception):
    """Raised when a document filename cannot be safely used."""


def _safe_filename(filename: str | None) -> str:
    normalized = (filename or "").replace("\\", "/")
    safe_name = PurePath(normalized).name.strip()
    if not safe_name or safe_name in {".", ".."}:
        raise InvalidDocumentFilenameError
    return safe_name


def _content_matches_extension(extension: str, content_type: str | None, content: bytes) -> bool:
    if content_type not in CONTENT_TYPES_BY_EXTENSION.get(extension, set()):
        return False
    if extension == ".pdf":
        return content.startswith(b"%PDF-")
    if extension == ".docx":
        return content.startswith(b"PK")
    try:
        content.decode("utf-8")
    except UnicodeDecodeError:
        return False
    return True


async def create_document(
    session: AsyncSession,
    storage: LocalStorage,
    workspace_id: UUID,
    owner_id: UUID,
    upload: UploadFile,
    max_size_bytes: int,
) -> Document:
    filename = _safe_filename(upload.filename)
    extension = PurePath(filename).suffix.lower()
    if extension not in CONTENT_TYPES_BY_EXTENSION:
        raise UnsupportedDocumentError

    content = await upload.read(max_size_bytes + 1)
    if len(content) > max_size_bytes:
        raise DocumentTooLargeError
    if not content:
        raise EmptyDocumentError
    if not _content_matches_extension(extension, upload.content_type, content):
        raise UnsupportedDocumentError

    storage_key = f"{workspace_id}/{uuid4()}{extension}"
    await storage.put(storage_key, content)
    document = Document(
        workspace_id=workspace_id,
        owner_id=owner_id,
        filename=filename,
        content_type=upload.content_type,
        storage_key=storage_key,
        size_bytes=len(content),
        status="pending",
    )
    session.add(document)
    try:
        await session.flush()
        ingestion_job = IngestionJob(
            document_id=document.id,
            workspace_id=workspace_id,
            status=IngestionJobStatus.PENDING,
        )
        session.add(ingestion_job)
        await session.commit()
    except Exception:
        await session.rollback()
        await storage.delete(storage_key)
        raise
    await session.refresh(document)
    document.ingestion_job_id = ingestion_job.id
    return document


async def list_documents(session: AsyncSession, workspace_id: UUID) -> list[Document]:
    result = await session.scalars(
        select(Document)
        .options(selectinload(Document.ingestion_jobs))
        .where(Document.workspace_id == workspace_id)
        .order_by(Document.created_at.desc())
    )
    documents = list(result)
    for document in documents:
        if document.ingestion_jobs:
            latest_job = max(document.ingestion_jobs, key=lambda job: job.created_at)
            document.ingestion_job_id = latest_job.id
    return documents


async def get_document(
    session: AsyncSession, workspace_id: UUID, document_id: UUID
) -> Document | None:
    return await session.scalar(
        select(Document).where(Document.id == document_id, Document.workspace_id == workspace_id)
    )


async def update_document(
    session: AsyncSession, document: Document, request: DocumentUpdateRequest
) -> Document:
    filename = _safe_filename(request.filename)
    extension = PurePath(filename).suffix.lower()
    current_extension = PurePath(document.filename).suffix.lower()
    if extension != current_extension or extension not in CONTENT_TYPES_BY_EXTENSION:
        raise InvalidDocumentFilenameError
    document.filename = filename
    await session.commit()
    await session.refresh(document)
    return document


async def delete_document(session: AsyncSession, storage: LocalStorage, document: Document) -> None:
    await storage.delete(document.storage_key)
    await session.delete(document)
    await session.commit()
