import uuid
from fastapi import APIRouter,Depends,HTTPException
from sqlalchemy import select
from app.database import get_db
from app.services.resume_tailoring_service import ResumeTailoringService
from app.models import UserProfile, MatchCriteria, JobListing

def load_context(db,user_id,listing_id,require_criteria=True):
    profile=db.scalar(select(UserProfile).where(UserProfile.user_id==user_id))
    listing=db.get(JobListing,listing_id)
    criteria=db.scalar(select(MatchCriteria).where(MatchCriteria.user_id==user_id))
    if profile is None or listing is None or (require_criteria and criteria is None): raise HTTPException(404,'Profile, listing or criteria not found')
    return profile,listing,criteria

router=APIRouter(tags=['resumes'])

@router.post('/users/{user_id}/listings/{listing_id}/resume/tailor')
def tailor(user_id:uuid.UUID,listing_id:uuid.UUID,db=Depends(get_db)):
    profile,listing,_=load_context(db,user_id,listing_id,False)
    try: return ResumeTailoringService().generateTailoredResume(profile,listing)
    except ValueError as exc: raise HTTPException(422,str(exc)) from exc
