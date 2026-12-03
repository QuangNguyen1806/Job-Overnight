
from pathlib import Path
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
    tags=["Resume"]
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
