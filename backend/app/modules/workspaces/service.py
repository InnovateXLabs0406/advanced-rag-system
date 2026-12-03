from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.models import User
from app.modules.workspaces.models import Workspace, WorkspaceMembership
from app.modules.workspaces.schemas import WorkspaceCreateRequest


class WorkspaceAlreadyExistsError(Exception):
    """Raised when a workspace slug is already in use."""


async def create_workspace(
    session: AsyncSession, owner: User, request: WorkspaceCreateRequest
) -> Workspace:
    workspace = Workspace(name=request.name, slug=request.slug.lower())
    session.add(workspace)
    await session.flush()
    session.add(WorkspaceMembership(workspace_id=workspace.id, user_id=owner.id, role="owner"))
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise WorkspaceAlreadyExistsError from None
    await session.refresh(workspace)
    return workspace


async def list_user_workspaces(session: AsyncSession, user: User) -> list[Workspace]:
    result = await session.scalars(
        select(Workspace)
        .join(WorkspaceMembership)
        .where(WorkspaceMembership.user_id == user.id)
        .order_by(Workspace.created_at)
    )
    return list(result)
