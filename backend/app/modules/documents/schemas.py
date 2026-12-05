from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    workspace_id: UUID
    owner_id: UUID
    filename: str
    content_type: str
    size_bytes: int
    status: str
    ingestion_job_id: UUID | None = None
    created_at: datetime
    updated_at: datetime


class DocumentUpdateRequest(BaseModel):
    filename: str = Field(min_length=1, max_length=512)

    @field_validator("filename")
    @classmethod
    def validate_filename(cls, value: str) -> str:
        normalized = value.replace("\\", "/").rsplit("/", 1)[-1].strip()
        if not normalized or normalized in {".", ".."}:
            raise ValueError("Filename must contain a file name")
        return normalized
