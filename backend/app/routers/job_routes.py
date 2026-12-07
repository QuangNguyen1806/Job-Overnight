
import logging

from datetime import datetime, timezone
from urllib.parse import urlparse
from uuid import UUID

import requests

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
)

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Company, JobListing

from app.routers.integration_auth import current_user_id

from app.schemas.job_schema import (
    JobImportRequest,
    JobListingOut,
)

from app.services.job_extraction_service import (
    JobExtractionService,
)

from app.services.job_requirements_service import (
    JobRequirementsService,
)


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/jobs",
    tags=["jobs"]
)

job_extractor = JobExtractionService()
requirements_extractor = JobRequirementsService()


def serialize_job(
    listing: JobListing,
    company: Company | None
):
    return {
        "listing_id": listing.listing_id,
        "company_id": listing.company_id,
        "company_name": company.name if company else None,

        "title": listing.title,
        "description": listing.description,
        "location": listing.location,

        "required_skills": listing.required_skills,
        "salary": listing.salary,

        "application_url": listing.application_url,
        "source": listing.source,
        "source_board_token": listing.source_board_token,
        "external_job_id": listing.external_job_id,
        "fetched_at": listing.fetched_at,
    }


@router.post(
    "/import",
    response_model=JobListingOut
)
def import_job(
    body: JobImportRequest,
    user_id: UUID = Depends(current_user_id),
    db: Session = Depends(get_db),
):

    job_url = body.url.strip()

    parsed_url = urlparse(job_url)

    if parsed_url.scheme != "https":
        raise HTTPException(
            status_code=400,
            detail="Only HTTPS job URLs are supported."
        )

    # Extract job data using the existing service.
    try:
        extracted = job_extractor.extractJob(job_url)

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        ) from exc

    except requests.RequestException as exc:
        logger.exception("Job retrieval failed.")

        raise HTTPException(
            status_code=502,
            detail="Unable to retrieve job listing."
        ) from exc

    if not extracted.get("title"):
        raise HTTPException(
            status_code=502,
            detail="Job title could not be retrieved."
        )

    # Extract required skills before writing to the database.
    try:
        requirements = requirements_extractor.extract_requirements(
            extracted["description"]
        )

    except Exception as exc:
        logger.exception("Job requirements extraction failed.")

        raise HTTPException(
            status_code=502,
            detail="Unable to extract job requirements."
        ) from exc

    board_token = parsed_url.path.strip("/").split("/")[0]

    company_name = extracted["company"].strip()

    # Reuse the company if it already exists.
    company_stmt = insert(Company).values(
        name=company_name,
        employee_reviews=[],
    )

    company_stmt = company_stmt.on_conflict_do_update(
        index_elements=["name"],
        set_={"name": company_name},
    ).returning(Company)

    company = db.scalars(company_stmt).one()

    listing_values = {
        "company_id": company.company_id,
        "title": extracted["title"],
        "description": extracted["description"],
        "location": extracted.get("location"),
        "required_skills": requirements.required_skills,
        "application_url": extracted["url"],
        "source": extracted["source"],
        "source_board_token": board_token,
        "external_job_id": extracted["job_id"],
        "fetched_at": datetime.now(timezone.utc),
    }

    # Prevent duplicate job listings.
    listing_stmt = insert(JobListing).values(
        **listing_values
    )

    listing_stmt = listing_stmt.on_conflict_do_update(
        index_elements=[
            "source",
            "source_board_token",
            "external_job_id",
        ],
        set_=listing_values,
    ).returning(JobListing)

    listing = db.scalars(
        listing_stmt,
        execution_options={"populate_existing": True}
    ).one()

    return serialize_job(listing, company)


@router.get(
    "/{listing_id}",
    response_model=JobListingOut
)
def get_job(
    listing_id: UUID,
    user_id: UUID = Depends(current_user_id),
    db: Session = Depends(get_db),
):

    listing = db.get(JobListing, listing_id)

    if listing is None:
        raise HTTPException(
            status_code=404,
            detail="Job listing not found."
        )

    return serialize_job(
        listing,
        listing.company
    )
