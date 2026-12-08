import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from app.database import get_db
from app.services.company_evaluation_service import CompanyEvaluationService
from app.services.labor_compliance_provider import labor_provider_from_env
from app.prompts.company_score_prompt import ai_company_scorer
from app.models import UserProfile, MatchCriteria, JobListing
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

router=APIRouter(tags=['companies'])
company_service=CompanyEvaluationService(labor_provider=labor_provider_from_env(),ai_scorer=ai_company_scorer)


@router.get('/users/{user_id}/listings/{listing_id}/company-evaluation')
def evaluate_company(
    user_id: uuid.UUID,
    listing_id: uuid.UUID,
    db=Depends(get_db),
    authenticated_user_id: uuid.UUID = Depends(current_user_id)
):
    require_owner(user_id, authenticated_user_id)

    _, listing, criteria = load_context(
        db, user_id, listing_id
    )

    if listing.company is None:
        raise HTTPException(404, 'Company not found')

    return company_service.evaluateCompany(
        listing.company,
        criteria.work_preference or {}
    )

