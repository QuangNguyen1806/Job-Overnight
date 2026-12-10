import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select

from app.database import get_db
from app.models import UserProfile, MatchCriteria, JobListing
from app.routers.company_routes import company_service
from app.services.evaluation_cache_service import (
    load_or_compute_evaluation,
)
from app.routers.integration_auth import (
    current_user_id,
    require_owner
)

def load_context(db,user_id,listing_id,require_criteria=True):
    profile=db.scalar(select(UserProfile).where(UserProfile.user_id==user_id))
    listing=db.get(JobListing,listing_id)
    criteria=db.scalar(select(MatchCriteria).where(MatchCriteria.user_id==user_id))
    if profile is None or listing is None or (require_criteria and criteria is None): raise HTTPException(404,'Profile, listing or criteria not found')
    return profile,listing,criteria

router=APIRouter(tags=['evaluations'])

@router.post('/users/{user_id}/listings/{listing_id}/evaluation')
def evaluate(
    user_id: uuid.UUID,
    listing_id: uuid.UUID,
    db=Depends(get_db),
    authenticated_user_id: uuid.UUID = Depends(current_user_id)
):
    require_owner(user_id, authenticated_user_id)

    profile, listing, criteria = load_context(
        db, user_id, listing_id
    )
    result = load_or_compute_evaluation(
        db,
        user_id,
        listing_id,
        profile,
        listing,
        criteria,
        company_service,
        recompute=True,
    )
    db.commit()
    return result
