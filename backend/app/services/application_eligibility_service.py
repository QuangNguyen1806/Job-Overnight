
import hashlib
import json

from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    UserProfile,
    MatchCriteria,
    JobListing,
)

from app.routers.company_routes import company_service

from app.services.match_evaluation_service import (
    MatchEvaluationService,
)


APPROVAL_DURATION = timedelta(hours=24)


def get_application_assessment(
    db: Session,
    user_id: UUID,
    listing_id: UUID,
):
    """
    Retrieve the user's current profile, matching criteria,
    job listing and evaluation results.
    """

    profile = db.scalar(
        select(UserProfile).where(
            UserProfile.user_id == user_id
        )
    )

    criteria = db.scalar(
        select(MatchCriteria).where(
            MatchCriteria.user_id == user_id
        )
    )

    listing = db.get(JobListing, listing_id)

    if listing is None:
        raise HTTPException(
            status_code=404,
            detail="Job listing not found.",
        )

    if profile is None:
        raise HTTPException(
            status_code=409,
            detail="Upload a resume before applying.",
        )

    if criteria is None:
        raise HTTPException(
            status_code=409,
            detail="Configure matching preferences first.",
        )

    service = MatchEvaluationService(company_service)

    result = service.evaluateJob(
        profile,
        listing,
        criteria,
    )

    company_result = (
        company_service.evaluateCompany(
            listing.company,
            criteria.work_preference or {},
        )
        if listing.company
        else {}
    )

    labor = company_result.get("labor")

    labor_compliant = (
        labor.get("compliant")
        if isinstance(labor, dict)
        else None
    )

    return {
        "evaluation": result,
        "labor": labor,
        "labor_compliant": labor_compliant,

        "minimum_match_score": max(
            50,
            criteria.minimum_match_score or 50
        ),

        "user_id": str(user_id),
        "listing_id": str(listing_id),
        "application_url": listing.application_url,

        "minimum_salary": criteria.minimum_salary,

        "mandatory_requirements":
            criteria.mandatory_requirements or [],

        "work_preference":
            criteria.work_preference or {},
    }


def assessment_hash(assessment: dict) -> str:
    """
    Generate a fingerprint of the reviewed assessment.

    If evaluation results or matching preferences change,
    the previous manual approval becomes invalid.
    """

    payload = json.dumps(
        assessment,
        sort_keys=True,
        default=str,
        separators=(",", ":"),
    )

    return hashlib.sha256(
        payload.encode("utf-8")
    ).hexdigest()


def is_automatically_eligible(assessment: dict) -> bool:

    result = assessment["evaluation"]

    labor = assessment.get("labor") or {}

    labor_compliant = assessment["labor_compliant"]

    labor_allowed = (
        labor_compliant is True
        or (
            labor_compliant is None
            and labor.get("status") in (
                "no_matching_records",
                "no_recent_records",
            )
        )
    )

    return (
        result.get("auto_apply_eligible") is True
        and labor_allowed
        and not result.get("failed_criteria")
        and not result.get("unknown_criteria")
    )


def require_manual_review_allowed(assessment: dict):
    """
    Allow manual review when information is missing.

    Do not allow manual approval when confirmed mandatory
    requirements have failed.
    """

    result = assessment["evaluation"]

    if result.get("failed_criteria"):
        raise HTTPException(
            status_code=409,
            detail={
                "message": "Mandatory requirements have failed.",
                "evaluation": result,
            },
        )

    if assessment["labor_compliant"] is False:
        raise HTTPException(
            status_code=409,
            detail=(
                "Recorded labor violations prevent autofill."
            ),
        )

    score = result.get("match_score")

    if (
        score is not None
        and score < assessment["minimum_match_score"]
    ):
        raise HTTPException(
            status_code=409,
            detail=(
                "Match score is below your minimum threshold."
            ),
        )

    if result.get("auto_apply_eligible") is False:
        raise HTTPException(
            status_code=409,
            detail={
                "message": (
                    "This job failed automatic eligibility."
                ),
                "evaluation": result,
            },
        )


def has_valid_manual_approval(
    application,
    assessment: dict,
) -> bool:
    """
    Check whether manual approval exists, has not expired
    and matches the current evaluation.
    """

    if application is None:
        return False

    approved_at = application.manual_autofill_approved_at

    if approved_at is None:
        return False

    if approved_at.tzinfo is None:
        approved_at = approved_at.replace(
            tzinfo=timezone.utc
        )

    now = datetime.now(timezone.utc)

    if approved_at > now:
        return False

    if now - approved_at > APPROVAL_DURATION:
        return False

    return (
        application.manual_autofill_review_hash
        == assessment_hash(assessment)
    )


def require_application_eligibility(
    db: Session,
    user_id: UUID,
    listing_id: UUID,
):
    """
    Strict automatic eligibility.

    Retained for the original automatic application
    workflow and legacy Playwright endpoint.
    """

    assessment = get_application_assessment(
        db=db,
        user_id=user_id,
        listing_id=listing_id,
    )

    if not is_automatically_eligible(assessment):
        raise HTTPException(
            status_code=409,
            detail={
                "message": (
                    "This job is not automatically eligible."
                ),
                "evaluation": assessment["evaluation"],
            },
        )

    return assessment["evaluation"]


def require_autofill_authorization(
    db: Session,
    user_id: UUID,
    listing_id: UUID,
    application=None,
):
    """
    Authorize autofill using either:

    1. Strict automatic eligibility.
    2. A valid, previously stored manual approval.
    """

    if application is not None:
        if (
            application.user_id != user_id
            or application.listing_id != listing_id
        ):
            raise HTTPException(
                status_code=403,
                detail="Application ownership mismatch.",
            )

    assessment = get_application_assessment(
        db=db,
        user_id=user_id,
        listing_id=listing_id,
    )

    # Automatic eligibility takes precedence.
    if is_automatically_eligible(assessment):
        return assessment["evaluation"]

    # Confirm that manual review is permitted.
    require_manual_review_allowed(assessment)

    # Check the persisted manual approval.
    if has_valid_manual_approval(
        application,
        assessment,
    ):
        return assessment["evaluation"]

    raise HTTPException(
        status_code=409,
        detail={
            "message": (
                "Manual review and approval are required "
                "before autofill can begin."
            ),
            "evaluation": assessment["evaluation"],
        },
    )
