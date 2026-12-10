import hashlib
import json
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.models import EvaluationResult
from app.services.match_evaluation_service import (
    MatchEvaluationService,
    profile_skills,
)


def evaluation_inputs_fingerprint(profile, criteria, listing) -> str:
    company = getattr(listing, "company", None)
    description = getattr(listing, "description", None) or ""
    payload = {
        "profile_skills": sorted(profile_skills(profile)),
        "criteria": {
            "minimum_salary": criteria.minimum_salary,
            "minimum_match_score": criteria.minimum_match_score,
            "mandatory_requirements": criteria.mandatory_requirements or [],
            "work_preference": criteria.work_preference or {},
        },
        "listing": {
            "required_skills": sorted(listing.required_skills or []),
            "salary": listing.salary,
            "location": listing.location,
            "title": listing.title,
            "description_digest": hashlib.sha256(
                description.encode("utf-8")
            ).hexdigest()[:32],
            "company_id": str(listing.company_id) if listing.company_id else None,
            "company_state": getattr(company, "state", None) if company else None,
        },
    }
    encoded = json.dumps(
        payload,
        sort_keys=True,
        default=str,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def evaluation_row_to_result(row: EvaluationResult) -> dict:
    unknown = row.unknown_criteria or []
    if not isinstance(unknown, list):
        unknown = []
    return {
        "match_score": row.match_score,
        "resume_score": row.resume_score,
        "company_score": row.company_score,
        "failed_criteria": row.failed_criteria or [],
        "unknown_criteria": unknown,
        "auto_apply_eligible": row.auto_apply_eligible,
        "explanation": row.explanation,
        "labor": row.labor,
        "company_evaluation": row.company_evaluation,
    }


def upsert_evaluation_result(
    db,
    user_id: UUID,
    listing_id: UUID,
    result: dict,
    inputs_fingerprint: str,
) -> None:
    values = {
        "match_score": result.get("match_score"),
        "resume_score": result.get("resume_score"),
        "company_score": result.get("company_score"),
        "failed_criteria": result.get("failed_criteria") or [],
        "unknown_criteria": result.get("unknown_criteria") or [],
        "explanation": result.get("explanation"),
        "auto_apply_eligible": result.get("auto_apply_eligible"),
        "labor": result.get("labor"),
        "company_evaluation": result.get("company_evaluation"),
        "inputs_fingerprint": inputs_fingerprint,
        "evaluated_at": datetime.now(timezone.utc),
    }
    stmt = insert(EvaluationResult).values(
        user_id=user_id,
        listing_id=listing_id,
        **values,
    )
    db.execute(
        stmt.on_conflict_do_update(
            index_elements=["user_id", "listing_id"],
            set_=values,
        )
    )


def load_or_compute_evaluation(
    db,
    user_id: UUID,
    listing_id: UUID,
    profile,
    listing,
    criteria,
    company_service,
    *,
    recompute: bool = False,
) -> dict:
    fingerprint = evaluation_inputs_fingerprint(profile, criteria, listing)
    stored = db.scalar(
        select(EvaluationResult).where(
            EvaluationResult.user_id == user_id,
            EvaluationResult.listing_id == listing_id,
        )
    )

    if (
        not recompute
        and stored is not None
        and stored.inputs_fingerprint == fingerprint
    ):
        return evaluation_row_to_result(stored)

    service = MatchEvaluationService(company_service)
    result = service.evaluateJob(profile, listing, criteria)
    upsert_evaluation_result(
        db,
        user_id,
        listing_id,
        result,
        fingerprint,
    )
    return result