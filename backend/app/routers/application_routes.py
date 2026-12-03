
import json
import logging
import re

from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock
from urllib.parse import urlsplit
from uuid import uuid4

from fastapi import (
    APIRouter,
    UploadFile,
    File,
    Form,
    HTTPException
)

from app.services.auto_fill_service import (
    AutoFillService
)

from app.schemas.application_schema import (
    AutofillOut,
    ApplicationStatusOut,
    ApplicationFieldsOut
)


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/api/applications",
    tags=["Applications"]
)


MAX_FILE_SIZE = 5 * 1024 * 1024

MAX_PROFILE_SIZE = 256 * 1024


# Temporary storage for local integration testing.
# Replace with SQLAlchemy database operations later.
applications = {}

applications_lock = Lock()


SUPPORTED_HOSTS = {
    "boards.greenhouse.io",
    "job-boards.greenhouse.io"
}


# ==========================================
# VALIDATE APPLICATION URL
# ==========================================

def validateApplicationURL(application_url):

    try:

        parsed = urlsplit(application_url)

        valid = (
            parsed.scheme == "https"

            and parsed.hostname in SUPPORTED_HOSTS

            and parsed.username is None

            and parsed.password is None

            and parsed.port in (None, 443)

            and re.fullmatch(
                r"/[A-Za-z0-9_-]+/jobs/\d+/?",
                parsed.path
            )
        )

    except ValueError:

        valid = False

    if not valid:

        raise HTTPException(
            status_code=400,
            detail="A supported Greenhouse job URL is required."
        )

    # Reconstruct the URL without arbitrary query parameters.
    return f"https://{parsed.hostname}{parsed.path}"


# ==========================================
# RETRIEVE APPLICATION
# ==========================================

def getApplication(application_id):

    with applications_lock:

        application = applications.get(application_id)

    if application is None:

        raise HTTPException(
            status_code=404,
            detail="Application not found."
        )

    return application


# ==========================================
# START AUTOFILL
# ==========================================

@router.post(
    "/autofill",
    response_model=AutofillOut,
    status_code=201
)
def autofill_application(

    application_url: str = Form(...),

    user_profile: str = Form(...),

    resume: UploadFile = File(...)

):

    application_url = validateApplicationURL(
        application_url
    )

    # Validate the supplied profile.
    if len(user_profile.encode("utf-8")) > MAX_PROFILE_SIZE:

        raise HTTPException(
            status_code=413,
            detail="User profile is too large."
        )

    try:

        profile = json.loads(user_profile)

    except json.JSONDecodeError:

        raise HTTPException(
            status_code=422,
            detail="User profile must be valid JSON."
        )

    if not isinstance(profile, dict) or not profile:

        raise HTTPException(
            status_code=422,
            detail="A valid user profile is required."
        )

    if not profile.get("name") and not profile.get("first_name"):

        raise HTTPException(
            status_code=422,
            detail="Applicant name is required."
        )

    if not profile.get("email"):

        raise HTTPException(
            status_code=422,
            detail="Applicant email is required."
        )

    # Validate the uploaded resume.
    if (
        not resume.filename
        or not resume.filename.lower().endswith(".pdf")
    ):

        raise HTTPException(
            status_code=400,
            detail="Only PDF resumes are supported."
        )

    content = resume.file.read(MAX_FILE_SIZE + 1)

    if len(content) > MAX_FILE_SIZE:

        raise HTTPException(
            status_code=413,
            detail="Resume exceeds the 5 MB limit."
        )

    if not content.startswith(b"%PDF-"):

        raise HTTPException(
            status_code=400,
            detail="Invalid PDF file."
        )

    application_id = str(uuid4())

    try:

        with TemporaryDirectory() as directory:

            resume_path = (
                Path(directory) / "resume.pdf"
            )

            resume_path.write_bytes(content)

            service = AutoFillService()

            result = service.run(
                application_url=application_url,

                resume_path=resume_path,

                user_profile=profile,

                interactive=False
            )

        application = {
            "application_id": application_id,

            "status": "pending_review",

            **result
        }

        with applications_lock:

            applications[application_id] = application

        return application

    except Exception as error:

        logger.error(
            "Autofill failed: %s",
            type(error).__name__
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to complete autofill."
        )


# ==========================================
# GET APPLICATION STATUS
# ==========================================

@router.get(
    "/{application_id}/status",
    response_model=ApplicationStatusOut
)
def get_application_status(application_id: str):

    return getApplication(application_id)


# ==========================================
# GET APPLICATION FIELDS
# ==========================================

@router.get(
    "/{application_id}/fields",
    response_model=ApplicationFieldsOut
)
def get_application_fields(application_id: str):

    application = getApplication(application_id)

    return {
        "application_id": application_id,

        "fields": application["fields"]
    }
