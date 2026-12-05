from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.models import User
from app.modules.ingestion.models import IngestionJob
from app.modules.workspaces.models import WorkspaceMembership


async def get_ingestion_job_for_user(
    session: AsyncSession, job_id: UUID, user: User
) -> IngestionJob | None:
    """Fetch a job only when the user belongs to its workspace."""

    return await session.scalar(
        select(IngestionJob)
        .join(
            WorkspaceMembership,
            WorkspaceMembership.workspace_id == IngestionJob.workspace_id,
        )
        .where(IngestionJob.id == job_id, WorkspaceMembership.user_id == user.id)
    )
