from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user, get_db_session, require_workspace_membership
from app.modules.auth.models import User
from app.modules.workspaces.models import WorkspaceMembership
from app.modules.workspaces.schemas import WorkspaceCreateRequest, WorkspaceResponse
from app.modules.workspaces.service import (
    WorkspaceAlreadyExistsError,
    create_workspace,
    list_user_workspaces,
)

router = APIRouter(prefix="/workspaces", tags=["workspaces"])


@router.post("", response_model=WorkspaceResponse, status_code=status.HTTP_201_CREATED)
async def create(
    request: WorkspaceCreateRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> WorkspaceResponse:
    try:
        return await create_workspace(session, current_user, request)
    except WorkspaceAlreadyExistsError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A workspace with this slug already exists",
        ) from None


@router.get("", response_model=list[WorkspaceResponse])
async def list_workspaces(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> list[WorkspaceResponse]:
    return await list_user_workspaces(session, current_user)


@router.get("/{workspace_id}/access")
async def workspace_access(
    workspace_id: UUID,
    membership: WorkspaceMembership = Depends(require_workspace_membership),
) -> dict[str, str]:
    """Return the current user's access role for a workspace."""

    return {"workspace_id": str(workspace_id), "role": membership.role}
