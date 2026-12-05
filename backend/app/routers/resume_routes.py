
from pathlib import Path
from app.routers.integration_auth import current_user_id
from tempfile import TemporaryDirectory
import logging

from fastapi import Depends, HTTPException

from app.services.resume_analysis_service import (
    ResumeAnalysisService
)

from app.schemas.resume_schema import (
    ResumeAnalysisRequest,
    JobComparisonRequest,
    FullAnalysisRequest,
    ResumeAnalysisOut,
    JobComparisonOut,
    FullAnalysisOut
)
from fastapi import APIRouter, UploadFile, File, HTTPException

from app.services.resume_extraction_service import (
    ResumeExtractionService
)

from app.prompts.schema import Resume


router = APIRouter(
    prefix="/api/resume",
    tags=["Resume"], dependencies=[Depends(current_user_id)]
)

MAX_FILE_SIZE = 5 * 1024 * 1024


@router.post("/extract", response_model=Resume)
def extract_resume(file: UploadFile = File(...)):

    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported."
        )

    content = file.file.read(MAX_FILE_SIZE + 1)

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File exceeds the 5 MB limit."
        )

    if not content.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=400,
            detail="Invalid PDF file."
        )

    try:

        with TemporaryDirectory() as directory:

            file_path = Path(directory) / "resume.pdf"

            file_path.write_bytes(content)

            service = ResumeExtractionService()

            result = service.extract_resume(file_path)

            return result

    except Exception as error:

        print(f"Resume extraction failed: {type(error).__name__}")

        raise HTTPException(
            status_code=500,
            detail="Resume extraction failed."
        )





logger = logging.getLogger(__name__)


def get_analysis_service():
    return ResumeAnalysisService()


# ==========================================
# GENERAL RESUME ANALYSIS
# ==========================================

@router.post(
    "/analyze",
    response_model=ResumeAnalysisOut
)
def analyze_resume(
    body: ResumeAnalysisRequest,
    service: ResumeAnalysisService = Depends(
        get_analysis_service
    )
):

    try:

        return service.analyzeResume(
            user_profile=body.user_profile
        )

    except Exception:

        logger.error("Resume analysis failed.")

        raise HTTPException(
            status_code=500,
            detail="Unable to analyze resume."
        )


# ==========================================
# RESUME AND JOB COMPARISON
# ==========================================

@router.post(
    "/compare",
    response_model=JobComparisonOut
)
def compare_resume(
    body: JobComparisonRequest,
    service: ResumeAnalysisService = Depends(
        get_analysis_service
    )
):

    try:

        return service.compareRequirements(
            user_profile=body.user_profile,
            job_listing=body.job_listing
        )

    except Exception:

        logger.error("Job comparison failed.")

        raise HTTPException(
            status_code=500,
            detail="Unable to compare resume against job."
        )


# ==========================================
# COMPLETE RESUME ANALYSIS
# ==========================================

@router.post(
    "/full-analysis",
    response_model=FullAnalysisOut
)
def full_analysis(
    body: FullAnalysisRequest,
    service: ResumeAnalysisService = Depends(
        get_analysis_service
    )
):

    try:

        return service.run(
            user_profile=body.user_profile,
            job_listing=body.job_listing
        )

    except Exception:

        logger.error("Full resume analysis failed.")

        raise HTTPException(
            status_code=500,
            detail="Unable to complete resume analysis."
        )

# Persistent, user-scoped resume workflow.
from uuid import UUID
from fastapi import Response
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User, UserProfile, ResumeRecord
from app.routers.integration_auth import current_user_id
from app.schemas.resume_schema import StoredResumeOut, StoredComparisonRequest


def stored_resume(db, user_id):
    record = db.scalar(select(ResumeRecord).where(ResumeRecord.user_id == user_id))
    if record is None:
        raise HTTPException(404, 'No stored resume.')
    return record


def serialize_resume(record):
    return StoredResumeOut(resume_id=record.resume_id, filename=record.filename,
                           profile=record.profile_data, updated_at=record.updated_at,
                           analysis=record.analysis)


def sync_profile(db, user_id, data, text=None):
    profile = db.scalar(select(UserProfile).where(UserProfile.user_id == user_id))
    if profile is None:
        profile = UserProfile(user_id=user_id)
        db.add(profile)
    if text is not None:
        profile.resume_text = text
    profile.education = data['education']
    profile.work_experience = data['experience']
    profile.projects = data['projects']
    profile.skills = list(dict.fromkeys(data['technical_skills'] + data['soft_skills']))


@router.post('/profile', response_model=StoredResumeOut)
def upload_profile(file: UploadFile = File(...), user_id: UUID = Depends(current_user_id), db: Session = Depends(get_db)):
    if db.get(User, user_id) is None:
        raise HTTPException(404, 'User not found.')
    content = file.file.read(MAX_FILE_SIZE + 1)
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(413, 'File exceeds 5 MB.')
    if not file.filename or not file.filename.lower().endswith('.pdf') or not content.startswith(b'%PDF-'):
        raise HTTPException(400, 'A PDF is required.')
    try:
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'resume.pdf'
            path.write_bytes(content)
            service = ResumeExtractionService()
            data = service.extract_resume(path).model_dump(mode='json')
            text = service.extract_pdf_content(path)['text']
        record = db.scalar(select(ResumeRecord).where(ResumeRecord.user_id == user_id))
        if record is None:
            record = ResumeRecord(user_id=user_id)
            db.add(record)
        record.filename = Path(file.filename.replace('\\', '/')).name[:255]
        record.pdf = content
        record.extracted_data = data
        record.profile_data = data
        record.analysis = None
        sync_profile(db, user_id, data, text)
        db.commit()
        db.refresh(record)
        return serialize_resume(record)
    except Exception:
        db.rollback()
        raise HTTPException(500, 'Unable to extract or save resume.')


@router.get('/profile', response_model=StoredResumeOut)
def get_profile(user_id: UUID = Depends(current_user_id), db: Session = Depends(get_db)):
    return serialize_resume(stored_resume(db, user_id))


@router.put('/profile', response_model=StoredResumeOut)
def update_profile(body: Resume, user_id: UUID = Depends(current_user_id), db: Session = Depends(get_db)):
    record = stored_resume(db, user_id)
    record.profile_data = body.model_dump(mode='json')
    record.analysis = None
    sync_profile(db, user_id, record.profile_data)
    db.commit()
    db.refresh(record)
    return serialize_resume(record)


@router.get('/profile/file')
def get_resume_file(user_id: UUID = Depends(current_user_id), db: Session = Depends(get_db)):
    record = stored_resume(db, user_id)
    return Response(record.pdf, media_type='application/pdf', headers={'Content-Disposition': 'attachment; filename="resume.pdf"', 'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff'})


@router.delete('/profile', status_code=204)
def delete_profile(user_id: UUID = Depends(current_user_id), db: Session = Depends(get_db)):
    db.delete(stored_resume(db, user_id))
    profile = db.scalar(select(UserProfile).where(UserProfile.user_id == user_id))
    if profile:
        profile.resume_text = None
        profile.education = []
        profile.work_experience = []
        profile.projects = []
        profile.skills = []
    db.commit()
    return Response(status_code=204)


@router.post('/profile/analyze', response_model=ResumeAnalysisOut)
def analyze_profile(user_id: UUID = Depends(current_user_id), db: Session = Depends(get_db), service: ResumeAnalysisService = Depends(get_analysis_service)):
    record = stored_resume(db, user_id)
    if record.analysis is None:
        try:
            result = ResumeAnalysisOut.model_validate(service.analyzeResume(record.profile_data))
            record.analysis = result.model_dump(mode='json')
            db.commit()
            return result
        except Exception:
            db.rollback()
            raise HTTPException(500, 'Unable to analyze resume.')
    return record.analysis


@router.post('/profile/compare', response_model=JobComparisonOut)
def compare_profile(body: StoredComparisonRequest, user_id: UUID = Depends(current_user_id), db: Session = Depends(get_db), service: ResumeAnalysisService = Depends(get_analysis_service)):
    record = stored_resume(db, user_id)
    try:
        return service.compareRequirements(record.profile_data, body.job_listing)
    except Exception:
        raise HTTPException(500, 'Unable to compare resume.')
