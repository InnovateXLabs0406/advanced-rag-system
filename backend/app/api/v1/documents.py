from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import (
    get_current_user,
    get_db_session,
    get_storage,
    require_workspace_membership,
)
from app.core.config import get_settings
from app.infrastructure.storage.local import LocalStorage
from app.modules.auth.models import User
from app.modules.documents.models import Document
from app.modules.documents.schemas import DocumentResponse, DocumentUpdateRequest
from app.modules.documents.service import (
    DocumentTooLargeError,
    EmptyDocumentError,
    InvalidDocumentFilenameError,
    UnsupportedDocumentError,
    create_document,
    delete_document,
    get_document,
    list_documents,
    update_document,
)

router = APIRouter(prefix="/workspaces/{workspace_id}/documents", tags=["documents"])


@router.post("/upload", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    workspace_id: UUID,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    _: object = Depends(require_workspace_membership),
    session: AsyncSession = Depends(get_db_session),
    storage: LocalStorage = Depends(get_storage),
) -> Document:
    try:
        return await create_document(
            session,
            storage,
            workspace_id,
            current_user.id,
            file,
            get_settings().max_upload_size_bytes,
        )
    except UnsupportedDocumentError:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Supported files are PDF, DOCX, TXT, and CSV",
        ) from None
    except InvalidDocumentFilenameError:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Uploaded file must have a valid filename",
        ) from None
    except DocumentTooLargeError:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Uploaded file exceeds the configured size limit",
        ) from None
    except EmptyDocumentError:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Uploaded file must not be empty",
        ) from None


@router.get("", response_model=list[DocumentResponse])
async def list_workspace_documents(
    workspace_id: UUID,
    _: object = Depends(require_workspace_membership),
    session: AsyncSession = Depends(get_db_session),
) -> list[Document]:
    return await list_documents(session, workspace_id)


@router.get("/{document_id}", response_model=DocumentResponse)
async def read_document(
    workspace_id: UUID,
    document_id: UUID,
    _: object = Depends(require_workspace_membership),
    session: AsyncSession = Depends(get_db_session),
) -> Document:
    document = await get_document(session, workspace_id, document_id)
    if document is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    return document


@router.patch("/{document_id}", response_model=DocumentResponse)
async def edit_document(
    workspace_id: UUID,
    document_id: UUID,
    request: DocumentUpdateRequest,
    _: object = Depends(require_workspace_membership),
    session: AsyncSession = Depends(get_db_session),
) -> Document:
    document = await get_document(session, workspace_id, document_id)
    if document is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    try:
        return await update_document(session, document, request)
    except InvalidDocumentFilenameError:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Renamed document must keep its supported file extension",
        ) from None


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_document(
    workspace_id: UUID,
    document_id: UUID,
    _: object = Depends(require_workspace_membership),
    session: AsyncSession = Depends(get_db_session),
    storage: LocalStorage = Depends(get_storage),
) -> None:
    document = await get_document(session, workspace_id, document_id)
    if document is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    await delete_document(session, storage, document)
