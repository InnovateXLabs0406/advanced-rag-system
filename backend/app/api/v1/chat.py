from uuid import UUID

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user, get_db_session, require_workspace_membership
from app.core.config import get_settings
from app.modules.auth.models import User
from app.modules.embeddings.service import create_embedding_provider
from app.modules.generation.schemas import ChatRequest, ChatResponse
from app.modules.generation.service import generate_answer
from app.modules.retrieval.service import search_workspace

router = APIRouter(prefix="/workspaces/{workspace_id}", tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
async def chat(
    workspace_id: UUID,
    request: ChatRequest,
    http_request: Request,
    current_user: User = Depends(get_current_user),
    _membership: object = Depends(require_workspace_membership),
    session: AsyncSession = Depends(get_db_session),
) -> ChatResponse:
    del current_user
    results, provider, degraded = await search_workspace(
        getattr(http_request.app.state, "opensearch_client", None),
        get_settings(),
        workspace_id,
        request.question,
        request.top_k,
        embedding_provider=create_embedding_provider(get_settings()),
        session=session,
    )
    return await generate_answer(get_settings(), request.question, results, provider, degraded)
