
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field


class JobImportRequest(BaseModel):
    url: str = Field(
        min_length=1,
        max_length=2048
    )


class ExtractedJobRequirements(BaseModel):
    required_skills: list[str]


class JobListingOut(BaseModel):
    listing_id: UUID
    company_id: UUID | None
    company_name: str | None

    title: str
    description: str | None
    location: str | None

    required_skills: list[str]
    salary: Decimal | None

    application_url: str | None
    source: str | None
    source_board_token: str | None
    external_job_id: str | None
    fetched_at: datetime | None
