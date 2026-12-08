
import logging

from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    UploadFile,
    File,
    Response
)
import unicodedata
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db

from app.models import JobListing, User, UserProfile

from app.routers.integration_auth import current_user_id

from app.services.resume_extraction_service import (
    ResumeExtractionService
)

from app.services.resume_tailoring_service import (
    ResumeTailoringService
)

from app.services.resume_analysis_service import (
    ResumeAnalysisService
)

from app.prompts.schema import Resume

from app.schemas.resume_schema import (
    StoredResumeOut,
    StoredComparisonRequest,
    ResumeAnalysisOut,
    JobComparisonOut,
    TailoredResumeOut
)

from app.schemas.application_preferences_schema import (
    SupplementalFormOut,
    SUPPLEMENTAL_FORM_SECTIONS,
    load_questions_intro,
    preferences_from_extracted,
)


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/resume",
    tags=["Resume"]
)

MAX_FILE_SIZE = 5 * 1024 * 1024


# ==========================================
# SERVICE DEPENDENCY
# ==========================================

def get_analysis_service():
    return ResumeAnalysisService()


def get_tailoring_service():
    return ResumeTailoringService()


# ==========================================
# RETRIEVE STORED RESUME
# ==========================================

def stored_resume(db: Session, user_id: UUID):

    profile = db.scalar(
        select(UserProfile).where(
            UserProfile.user_id == user_id
        )
    )

    if profile is None or profile.extracted_data is None:
        raise HTTPException(
            status_code=404,
            detail="No stored resume."
        )

    return profile


# ==========================================
# SERIALIZE STORED RESUME
# ==========================================

def serialize_resume(profile: UserProfile):

    return StoredResumeOut(
        profile_id=profile.profile_id,
        profile=profile.extracted_data
    )


# ==========================================
# SYNCHRONIZE USER PROFILE
# ==========================================

def sync_profile(
    db: Session,
    user_id: UUID,
    data: dict,
    text: str | None = None
):

    profile = db.scalar(
        select(UserProfile).where(
            UserProfile.user_id == user_id
        )
    )

    if profile is None:

        profile = UserProfile(user_id=user_id)

        db.add(profile)

    if text is not None:
        profile.resume_text = unicodedata.normalize(
            "NFC",
            text.replace("\x00", "")
        )

    if "application_preferences" in data:
        validated = preferences_from_extracted(data)
        data["application_preferences"] = validated

    profile.extracted_data = data

    profile.education = data.get("education", [])

    profile.work_experience = data.get(
        "experience", []
    )

    profile.projects = data.get("projects", [])

    profile.skills = list(
        dict.fromkeys(
            data.get("technical_skills", [])
            + data.get("soft_skills", [])
        )
    )

    db.flush()

    return profile


# ==========================================
# UPLOAD AND EXTRACT RESUME
# ==========================================

@router.post(
    "/profile",
    response_model=StoredResumeOut
)
def upload_profile(
    file: UploadFile = File(...),
    user_id: UUID = Depends(current_user_id),
    db: Session = Depends(get_db)
):

    if db.get(User, user_id) is None:
        raise HTTPException(
            status_code=404,
            detail="User not found."
        )

    if (
        not file.filename
        or not file.filename.lower().endswith(".pdf")
    ):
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

            path = Path(directory) / "resume.pdf"

            path.write_bytes(content)

            service = ResumeExtractionService()

            data = service.extract_resume(
                path
            ).model_dump(mode="json")

            text = service.extract_pdf_content(
                path
            )["text"]

        existing = db.scalar(
            select(UserProfile).where(
                UserProfile.user_id == user_id
            )
        )

        if (
            existing is not None
            and existing.extracted_data
            and isinstance(
                existing.extracted_data.get(
                    "application_preferences"
                ),
                dict,
            )
        ):
            data["application_preferences"] = (
                existing.extracted_data[
                    "application_preferences"
                ]
            )

        profile = sync_profile(
            db=db,
            user_id=user_id,
            data=data,
            text=text
        )

        return serialize_resume(profile)

    except HTTPException:
        raise

    except Exception as exc:

        logger.exception("Unable to extract or save resume.")

        raise HTTPException(
            status_code=500,
            detail="Unable to extract or save resume."
        ) from exc

# ==========================================
# GET STORED RESUME
# ==========================================

@router.get(
    "/profile/supplemental-questions",
    response_model=SupplementalFormOut,
)
def get_supplemental_questions(
    user_id: UUID = Depends(current_user_id),
):
    return SupplementalFormOut(
        intro=load_questions_intro(),
        sections=SUPPLEMENTAL_FORM_SECTIONS,
    )


@router.get(
    "/profile",
    response_model=StoredResumeOut
)
def get_profile(
    user_id: UUID = Depends(current_user_id),
    db: Session = Depends(get_db)
):

    profile = stored_resume(db, user_id)

    return serialize_resume(profile)


# ==========================================
# UPDATE STORED RESUME
# ==========================================

@router.put(
    "/profile",
    response_model=StoredResumeOut
)
def update_profile(
    body: Resume,
    user_id: UUID = Depends(current_user_id),
    db: Session = Depends(get_db)
):

    stored_resume(db, user_id)

    try:

        data = body.model_dump(mode="json")

        profile = sync_profile(
            db=db,
            user_id=user_id,
            data=data
        )

        return serialize_resume(profile)

    except HTTPException:
        raise

    except Exception as exc:

        logger.error("Unable to update resume profile.")

        raise HTTPException(
            status_code=500,
            detail="Unable to update resume profile."
        ) from exc


# ==========================================
# DELETE STORED RESUME INFORMATION
# ==========================================

@router.delete(
    "/profile",
    status_code=204
)
def delete_profile(
    user_id: UUID = Depends(current_user_id),
    db: Session = Depends(get_db)
):

    profile = stored_resume(db, user_id)

    try:

        profile.resume_text = None

        profile.extracted_data = None

        profile.education = []

        profile.work_experience = []

        profile.projects = []

        profile.skills = []

        db.flush()

        return Response(status_code=204)

    except HTTPException:
        raise

    except Exception as exc:

        logger.error("Unable to delete resume information.")

        raise HTTPException(
            status_code=500,
            detail="Unable to delete resume information."
        ) from exc


# ==========================================
# ANALYZE STORED RESUME
# ==========================================

@router.post(
    "/profile/analyze",
    response_model=ResumeAnalysisOut
)
def analyze_profile(
    user_id: UUID = Depends(current_user_id),
    db: Session = Depends(get_db),
    service: ResumeAnalysisService = Depends(
        get_analysis_service
    )
):

    profile = stored_resume(db, user_id)

    try:

        result = service.analyzeResume(
            user_profile=profile.extracted_data
        )

        return ResumeAnalysisOut.model_validate(result)

    except Exception:

        logger.error("Resume analysis failed.")

        raise HTTPException(
            status_code=500,
            detail="Unable to analyze resume."
        )


# ==========================================
# COMPARE STORED RESUME AGAINST JOB
# ==========================================

@router.post(
    "/profile/compare",
    response_model=JobComparisonOut
)
def compare_profile(
    body: StoredComparisonRequest,
    user_id: UUID = Depends(current_user_id),
    db: Session = Depends(get_db),
    service: ResumeAnalysisService = Depends(
        get_analysis_service
    )
):

    profile = stored_resume(db, user_id)

    try:

        result = service.compareRequirements(
            user_profile=profile.extracted_data,
            job_listing=body.job_listing
        )

        return JobComparisonOut.model_validate(result)

    except Exception:

        logger.error("Job comparison failed.")

        raise HTTPException(
            status_code=500,
            detail="Unable to compare resume against job."
        )


# ==========================================
# TAILOR STORED RESUME TO A JOB LISTING
# ==========================================

@router.post(
    "/listings/{listing_id}/tailor",
    response_model=TailoredResumeOut
)
def tailor_profile(
    listing_id: UUID,
    user_id: UUID = Depends(current_user_id),
    db: Session = Depends(get_db),
    service: ResumeTailoringService = Depends(
        get_tailoring_service
    )
):

    profile = stored_resume(db, user_id)

    listing = db.get(JobListing, listing_id)

    if listing is None:
        raise HTTPException(
            status_code=404,
            detail="Job listing not found."
        )

    try:

        result = service.generateTailoredResume(
            user_profile=profile,
            job_listing=listing
        )

        return TailoredResumeOut.model_validate(result)

    except ValueError as exc:

        # Empty resume, AI unavailable, or output that
        # adds content not in the original resume.
        raise HTTPException(
            status_code=422,
            detail=str(exc)
        ) from exc
