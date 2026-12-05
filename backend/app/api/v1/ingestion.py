from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user, get_db_session
from app.modules.auth.models import User
from app.modules.ingestion.schemas import IngestionJobResponse
from app.modules.ingestion.service import get_ingestion_job_for_user

router = APIRouter(prefix="/ingestion", tags=["ingestion"])


@router.get("/jobs/{job_id}", response_model=IngestionJobResponse)
async def get_job_status(
    job_id: UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> IngestionJobResponse:
    job = await get_ingestion_job_for_user(session, job_id, current_user)
    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ingestion job not found",
        )
    return job
