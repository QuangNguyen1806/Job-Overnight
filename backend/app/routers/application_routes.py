
from pydantic import BaseModel, Field

import logging
import re
from app.services.application_eligibility_service import (
    require_application_eligibility,
)
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
from uuid import UUID
from datetime import datetime, timezone
from typing import Literal
from app.services.field_matcher import (
    SENSITIVE_RE,
    normalize
)

from fastapi import (
    APIRouter,
    UploadFile,
    File,
    Form,
    HTTPException,
    Depends,
    Response,
    Query
)

from sqlalchemy import select, func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, joinedload

from app.database import get_db

from app.models import (
    UserProfile,
    JobListing,
    JobApplication,
    ApplicationField
)
from app.services.notification_service import NotificationService

from app.routers.integration_auth import current_user_id

from app.schemas.application_preferences_schema import (
    preferences_from_extracted,
)

from app.services.auto_fill_service import AutoFillService

from app.schemas.application_schema import (
    AutofillOut,
    ApplicationStatusOut,
    ApplicationFieldsOut,
    PrepareApplicationRequest,
    PreparedApplicationOut,
    MapFieldsRequest,
    MapFieldsOut,
    SaveAutofillResultsRequest,
    ConfirmSubmissionRequest,
    ManualAutofillApprovalRequest,
    ApplicationTrackingOut,
    ApplicationListOut,
    ApplicationSummaryOut,
    ApplicationDetailOut
)

from app.services.application_eligibility_service import (
    get_application_assessment,
    assessment_hash,
    require_manual_review_allowed,
    require_autofill_authorization,
    require_application_eligibility,
)

logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/api/applications",
    tags=["Applications"]
)


MAX_FILE_SIZE = 5 * 1024 * 1024


SUPPORTED_HOSTS = {
    "boards.greenhouse.io",
    "job-boards.greenhouse.io"
}


def no_email_provider(to, subject, body, idempotency_key):
    raise RuntimeError("Email is sent by checkin_worker")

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

    return f"https://{parsed.hostname}{parsed.path}"


# ==========================================
# RETRIEVE APPLICATION
# ==========================================

def getApplication(
    application_id: UUID,
    user_id: UUID,
    db: Session
):

    application = db.scalar(
        select(JobApplication).where(
            JobApplication.application_id == application_id,
            JobApplication.user_id == user_id
        )
    )

    if application is None:

        raise HTTPException(
            status_code=404,
            detail="Application not found."
        )

    return application


# ==========================================
# CREATE OR RETRIEVE APPLICATION
# ==========================================

def getOrCreateApplication(
    user_id: UUID,
    listing_id: UUID,
    db: Session
):

    statement = (
        insert(JobApplication)
        .values(
            user_id=user_id,
            listing_id=listing_id,
            status="draft",
            autofill_status="not_started",
            submission_status="not_submitted"
        )
        .on_conflict_do_nothing(
            index_elements=["user_id", "listing_id"]
        )
        .returning(JobApplication.application_id)
    )

    created_id = db.execute(
        statement
    ).scalar_one_or_none()

    application = db.scalar(
        select(JobApplication)
        .where(
            JobApplication.user_id == user_id,
            JobApplication.listing_id == listing_id
        )
        .with_for_update()
    )

    if application is None:

        raise HTTPException(
            status_code=500,
            detail="Unable to initialize application."
        )

    if application.submission_status != "not_submitted":

        raise HTTPException(
            status_code=409,
            detail="This application cannot be autofilled again."
        )

    if application.status in ("approved", "discarded"):

        raise HTTPException(
            status_code=409,
            detail="This application must be reopened before autofill."
        )

    return application, created_id is not None


# ==========================================
# SERIALIZE APPLICATION FIELD
# ==========================================

def serializeField(field):

    value = (
        field.value_json
        if field.value_json is not None
        else field.value
    )

    return {
        "field_id": field.external_field_key,

        "field_name": field.field_name,

        "type": field.field_type,

        "role": None,

        "required_field": field.required_field,

        "options": field.options or [],

        "typeahead": None,

        "value": value,

        "validation_status": field.validation_status,

        "review_reason": field.manual_reason
    }


# ==========================================
# SERIALIZE APPLICATION STATUS
# ==========================================

def serializeApplication(application):

    fields = [
        serializeField(field)
        for field in application.fields
    ]

    return {
        "application_id": application.application_id,

        "listing_id": application.listing_id,

        "status": application.status,

        "autofill_status": application.autofill_status,

        "submission_status": application.submission_status,

        "resume_uploaded": None,

        "total_fields": len(fields),

        "populated_fields": sum(
            field["value"] is not None
            for field in fields
        ),

        "verified_fields": sum(
            field["validation_status"] == "valid"
            for field in fields
        ),

        "manual_review_count": sum(
            field["validation_status"] == "manual_entry_required"
            for field in fields
        ),

        "browser_session_active": False,

        "last_error": application.last_error,

        "message": (
            "Autofill failed."
            if application.autofill_status == "error"
            else "Stored application record. No active browser session."
        ),

        "fields": fields
    }


# ==========================================
# SAVE AUTOFILL RESULTS
# ==========================================

def saveApplicationFields(
    application,
    result,
    db: Session
):

    # Replace previous field results when autofill is retried.
    application.fields.clear()

    db.flush()

    for field in result["fields"]:

        value = field.get("value")

        application_field = ApplicationField(

            external_field_key=field["field_id"],

            field_name=field["field_name"],

            field_type=field.get("type"),

            field_label=field["field_name"],

            options=field.get("options", []),

            value=(
                str(value)
                if value is not None
                and not isinstance(value, (list, dict, bool))
                else None
            ),

            value_json=(
                value
                if isinstance(value, (list, dict, bool))
                else None
            ),

            required_field=field.get(
                "required_field", False
            ),

            validation_status=field[
                "validation_status"
            ],

            manual_reason=field.get(
                "review_reason"
            )
        )

        application.fields.append(application_field)

    db.flush()


# ==========================================
# START AUTOFILL
# ==========================================

@router.post(
    "/autofill",
    response_model=AutofillOut,
    status_code=201
)
def autofill_application(

    response: Response,

    listing_id: UUID = Form(...),

    resume: UploadFile = File(...),

    user_id: UUID = Depends(current_user_id),

    db: Session = Depends(get_db)

):

    # STEP 1: Retrieve job listing.

    listing = db.get(
        JobListing,
        listing_id
    )

    if listing is None:

        raise HTTPException(
            status_code=404,
            detail="Job listing not found."
        )

    if not listing.application_url:

        raise HTTPException(
            status_code=400,
            detail="Job listing has no application URL."
        )

    application_url = validateApplicationURL(
        listing.application_url
    )


    require_application_eligibility(
        db=db,
        user_id=user_id,
        listing_id=listing_id,
    )
    # STEP 2: Retrieve stored resume.

    stored_profile = db.scalar(
        select(UserProfile).where(
            UserProfile.user_id == user_id
        )
    )

    if (
        stored_profile is None
        or not stored_profile.extracted_data
    ):

        raise HTTPException(
            status_code=404,
            detail="No stored resume found for this user."
        )

    profile = dict(
        stored_profile.extracted_data
    )

    profile["application_preferences"] = preferences_from_extracted(
        stored_profile.extracted_data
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


    # STEP 3: Validate PDF.

    if (
        not resume.filename
        or not resume.filename.lower().endswith(".pdf")
    ):

        raise HTTPException(
            status_code=400,
            detail="Only PDF resumes are supported."
        )

    content = resume.file.read(
        MAX_FILE_SIZE + 1
    )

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


    # STEP 4: Create or retrieve application.

    application, created = getOrCreateApplication(
        user_id=user_id,
        listing_id=listing_id,
        db=db
    )

    application.autofill_status = "data_retrieved"

    application.last_error = None

    db.flush()


    # STEP 5: Execute autofill.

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

                user_id=user_id,

                user_profile=profile,

                interactive=False
            )

    except Exception as error:

        logger.error(
            "Autofill failed: %s",
            type(error).__name__
        )

        application.autofill_status = "error"

        application.last_error = (
            "Unable to complete autofill."
        )

        db.flush()

        response.status_code = 200

        return {
            **serializeApplication(application),

            "application_url": application_url,

            "message": "Autofill failed. You may retry."
        }


    # STEP 6: Save field results.

    saveApplicationFields(
        application=application,
        result=result,
        db=db
    )


    # STEP 7: Update application status.

    application.status = "pending_review"

    application.autofill_status = result[
        "autofill_status"
    ]

    application.submission_status = "not_submitted"

    application.last_error = None

    db.flush()


    # STEP 8: Return results.

    if not created:

        response.status_code = 200

    return {
        **serializeApplication(application),

        "application_url": application_url,

        "resume_uploaded": result["resume_uploaded"],

        "fields": result["fields"],

        "browser_session_active": False,

        "message": (
            "Autofill preview completed and results saved. "
            "Application has not been submitted. "
            "The preview browser is closed."
        )
    }


# ==========================================
# GET APPLICATION STATUS
# ==========================================

@router.get(
    "/{application_id}/status",
    response_model=ApplicationStatusOut
)
def get_application_status(

    application_id: UUID,

    user_id: UUID = Depends(current_user_id),

    db: Session = Depends(get_db)

):

    application = getApplication(
        application_id,
        user_id,
        db
    )

    return serializeApplication(application)


# ==========================================
# GET APPLICATION FIELDS
# ==========================================

@router.get(
    "/{application_id}/fields",
    response_model=ApplicationFieldsOut
)
def get_application_fields(

    application_id: UUID,

    user_id: UUID = Depends(current_user_id),

    db: Session = Depends(get_db)

):

    application = getApplication(
        application_id,
        user_id,
        db
    )

    return {
        "application_id": application.application_id,

        "fields": [
            serializeField(field)
            for field in application.fields
        ]
    }


def getStoredProfile(user_id: UUID, db: Session):

    stored_profile = db.scalar(
        select(UserProfile).where(
            UserProfile.user_id == user_id
        )
    )

    if (
        stored_profile is None
        or not stored_profile.extracted_data
    ):
        raise HTTPException(
            status_code=404,
            detail="No stored resume found for this user."
        )

    profile = dict(stored_profile.extracted_data)

    profile["application_preferences"] = preferences_from_extracted(
        stored_profile.extracted_data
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

    return profile


def getLockedApplication(
    application_id: UUID,
    user_id: UUID,
    db: Session
):

    application = db.scalar(
        select(JobApplication)
        .where(
            JobApplication.application_id == application_id,
            JobApplication.user_id == user_id
        )
        .with_for_update()
    )

    if application is None:
        raise HTTPException(
            status_code=404,
            detail="Application not found."
        )

    return application


def ensureApplicationEditable(application):

    if (
        application.submission_status != "not_submitted"
        or application.status in ("approved", "discarded")
    ):
        raise HTTPException(
            status_code=409,
            detail="This application cannot be modified."
        )


def getApplicationURL(application, db: Session):

    listing = db.get(
        JobListing,
        application.listing_id
    )

    if listing is None or not listing.application_url:
        raise HTTPException(
            status_code=404,
            detail="Application job listing not found."
        )

    return validateApplicationURL(
        listing.application_url
    )


def verifyExtensionURL(application, supplied_url, db):

    expected_url = getApplicationURL(application, db)

    actual_url = validateApplicationURL(supplied_url)

    if actual_url.rstrip("/") != expected_url.rstrip("/"):
        raise HTTPException(
            status_code=400,
            detail="URL does not match the selected job listing."
        )

    return expected_url


def requiresManualEntry(field):

    unsupported_types = {
        "file",
        "hidden",
        "search",
        "radio",
        "checkbox",
        "submit",
        "button",
        "password"
    }

    if field.get("type") in unsupported_types:
        return True

    field_description = " ".join(
        str(field.get(key) or "")
        for key in (
            "id",
            "name",
            "label",
            "group_label",
            "placeholder"
        )
    )

    description = normalize(field_description)

    if SENSITIVE_RE.search(description):
        return True

    additional_sensitive_terms = (
        "citizenship",
        "sponsorship",
        "security clearance",
        "criminal history",
        "social security",
        "work authorization",
        "legally authorized",
        "disability",
        "veteran",
        "ethnicity",
        "gender",
        "signature",
        "certify",
        "consent",
        "password"
    )

    return any(
        term in description
        for term in additional_sensitive_terms
    )


class ResolveListingRequest(BaseModel):
    application_url: str = Field(min_length=1, max_length=2048)


@router.post("/resolve-listing")
def resolve_listing(
    body: ResolveListingRequest,
    user_id: UUID = Depends(current_user_id),
    db: Session = Depends(get_db)
):
    application_url = validateApplicationURL(body.application_url)
    board_token, _, external_job_id = urlsplit(application_url).path.strip("/").split("/")

    listing = db.scalar(select(JobListing).where(
        JobListing.source == "greenhouse",
        JobListing.source_board_token == board_token,
        JobListing.external_job_id == external_job_id
    ))
    if listing is None:
        raise HTTPException(status_code=404, detail="Job listing not found. Add this job through job discovery first.")
    if not listing.application_url:
        raise HTTPException(status_code=409, detail="Stored listing has no application URL.")
    stored_url = validateApplicationURL(listing.application_url)
    if stored_url.rstrip("/") != application_url.rstrip("/"):
        raise HTTPException(status_code=409, detail="Stored listing URL does not match this page.")
    return {"listing_id": listing.listing_id, "title": listing.title,
            "application_url": stored_url}




@router.post(
    "/manual-approval",
    response_model=PreparedApplicationOut,
    status_code=201
)
def approve_manual_autofill(
    body: ManualAutofillApprovalRequest,
    response: Response,
    user_id: UUID = Depends(current_user_id),
    db: Session = Depends(get_db)
):

    listing = db.get(
        JobListing,
        body.listing_id
    )

    if listing is None:
        raise HTTPException(
            status_code=404,
            detail="Job listing not found."
        )

    if not listing.application_url:
        raise HTTPException(
            status_code=400,
            detail="Job listing has no application URL."
        )

    application_url = validateApplicationURL(
        listing.application_url
    )

    getStoredProfile(user_id, db)

    assessment = get_application_assessment(
        db=db,
        user_id=user_id,
        listing_id=body.listing_id
    )

    require_manual_review_allowed(assessment)

    review_fields = (
        "match_score",
        "resume_score",
        "company_score",
        "failed_criteria",
        "unknown_criteria",
        "auto_apply_eligible",
    )

    current = assessment["evaluation"]

    for field in review_fields:

        if (
            field not in body.reviewed_evaluation
            or body.reviewed_evaluation[field]
            != current.get(field)
        ):
            raise HTTPException(
                status_code=409,
                detail=(
                    "The evaluation has changed. "
                    "Evaluate the job again before approving."
                )
            )

    if body.reviewed_labor != assessment["labor"]:
        raise HTTPException(
            status_code=409,
            detail=(
                "The labor assessment has changed. "
                "Review the latest evaluation."
            )
        )

    application, created = getOrCreateApplication(
        user_id=user_id,
        listing_id=body.listing_id,
        db=db
    )

    ensureApplicationEditable(application)

    application.manual_autofill_approved_at = (
        datetime.now(timezone.utc)
    )

    application.manual_autofill_review_hash = (
        assessment_hash(assessment)
    )

    db.flush()

    if not created:
        response.status_code = 200

    return {
        **serializeApplication(application),

        "application_url": application_url,

        "message": (
            "Manual autofill authorized. "
            "Review all populated fields before submission."
        )
    }


@router.post(
    "/prepare",
    response_model=PreparedApplicationOut,
    status_code=201
)
def prepare_application(
    body: PrepareApplicationRequest,
    response: Response,
    user_id: UUID = Depends(current_user_id),
    db: Session = Depends(get_db)
):

    listing = db.get(
        JobListing,
        body.listing_id
    )

    if listing is None:
        raise HTTPException(
            status_code=404,
            detail="Job listing not found."
        )

    if not listing.application_url:
        raise HTTPException(
            status_code=400,
            detail="Job listing has no application URL."
        )

    application_url = validateApplicationURL(
        listing.application_url
    )

    # Confirm that the user has a stored resume.
    getStoredProfile(user_id, db)
    

    application, created = getOrCreateApplication(
        user_id=user_id,
        listing_id=body.listing_id,
        db=db,
    )

    require_autofill_authorization(
        db=db,
        user_id=user_id,
        listing_id=body.listing_id,
        application=application,
    )
    if not created:
        response.status_code = 200

    return {
        **serializeApplication(application),

        "application_url": application_url,

        "message": (
            "Application prepared. "
            "Open the application website to begin autofill."
        )
    }


@router.post(
    "/{application_id}/map-fields",
    response_model=MapFieldsOut
)
def map_application_fields(
    application_id: UUID,
    body: MapFieldsRequest,
    user_id: UUID = Depends(current_user_id),
    db: Session = Depends(get_db)
):
    
    application = getLockedApplication(
        application_id,
        user_id,
        db
    )

    ensureApplicationEditable(application)

    require_autofill_authorization(
        db=db,
        user_id=user_id,
        listing_id=application.listing_id,
        application=application,
    )

    verifyExtensionURL(
        application,
        body.application_url,
        db
    )

    profile = getStoredProfile(user_id, db)

    application_fields = [
        field.model_dump()
        for field in body.fields
    ]

    application.autofill_status = "mapping_fields"
    application.last_error = None

    db.flush()

    # Exclude sensitive and unsupported fields
    # before any mapping stage.
    eligible_fields = [
        field
        for field in application_fields
        if not requiresManualEntry(field)
    ]

    service = AutoFillService()

    try:
        mapped_fields = service.prepareFieldMappings(
            user_profile=profile,
            application_fields=eligible_fields
        )

    except Exception as error:
        logger.error(
            "Field mapping failed: %s",
            type(error).__name__
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to map application fields."
        ) from error

    eligible_ids = {
        field["id"]
        for field in eligible_fields
    }

    mapped_fields = {
        field_id: value
        for field_id, value in mapped_fields.items()
        if field_id in eligible_ids
        and value is not None
    }

    unmapped_field_ids = []
    manual_review_field_ids = []
    pending_fields = []

    for field in application_fields:

        field_id = field["id"]

        manual_review = requiresManualEntry(field)

        if field_id not in mapped_fields:
            unmapped_field_ids.append(field_id)

            if field.get("required") or manual_review:
                manual_review_field_ids.append(field_id)

        needs_review = (
            field_id in manual_review_field_ids
        )

        pending_fields.append({
            "field_id": field_id,

            "field_name": (
                field.get("label") or field_id
            ),

            "type": field.get("type"),

            "required_field": field.get(
                "required", False
            ),

            "options": field.get("options", []),

            # Proposed answers are not yet actual
            # populated browser values.
            "value": None,

            "validation_status": (
                "manual_entry_required"
                if needs_review
                else "pending"
            ),

            "review_reason": (
                "Requires manual entry."
                if needs_review
                else None
            )
        })

    saveApplicationFields(
        application=application,
        result={"fields": pending_fields},
        db=db
    )

    application.autofill_status = "populating_form"

    db.flush()

    return {
        "application_id": application.application_id,

        "mapped_fields": mapped_fields,

        "unmapped_field_ids": unmapped_field_ids,

        "manual_review_field_ids": manual_review_field_ids
    }


@router.post(
    "/{application_id}/results",
    response_model=AutofillOut
)
def save_autofill_results(
    application_id: UUID,
    body: SaveAutofillResultsRequest,
    user_id: UUID = Depends(current_user_id),
    db: Session = Depends(get_db)
):

    application = getLockedApplication(
        application_id,
        user_id,
        db
    )

    ensureApplicationEditable(application)

    require_autofill_authorization(
        db=db,
        user_id=user_id,
        listing_id=application.listing_id,
        application=application,
    )

    application_url = verifyExtensionURL(
        application,
        body.application_url,
        db
    )

    if application.autofill_status not in (
        "populating_form",
        "review_required",
        "ready_for_review"
    ):
        raise HTTPException(
            status_code=409,
            detail="Application fields must be mapped first."
        )

    stored_fields = {
        field.external_field_key: field
        for field in application.fields
    }

    received_ids = {
        field.field_id
        for field in body.fields
    }

    if received_ids != set(stored_fields):
        raise HTTPException(
            status_code=422,
            detail="Results must match the detected application fields."
        )

    manual_review_required = False

    for result in body.fields:

        field = stored_fields[result.field_id]

            # Handle resume attachment separately.
        if (
            field.field_type == "file"
            and field.external_field_key == "resume"
        ):
            field.value = None
            field.value_json = None

            if body.resume_uploaded:
                field.validation_status = "valid"
                field.manual_reason = None
            else:
                field.validation_status = "manual_entry_required"
                field.manual_reason = "Resume must be attached."
                manual_review_required = True

            continue

        # Keep sensitive/manual answers on the job site.
        if field.validation_status == "manual_entry_required":
            field.value = None
            field.value_json = None
            manual_review_required = True
            continue

        value = result.value

        has_value = (
            value is not None
            and bool(value.strip())
        )

        field.value = value if has_value else None
        field.value_json = None

        field.validation_status = (
            result.validation_status
        )

        field.manual_reason = result.review_reason

        if field.required_field and not has_value:

            field.validation_status = (
                "manual_entry_required"
            )

            field.manual_reason = (
                "Required field was not populated."
            )

        elif not has_value and result.validation_status == "valid":

            field.validation_status = "pending"
            field.manual_reason = None

        elif has_value and result.validation_status != "valid":

            field.validation_status = (
                "manual_entry_required"
            )

            field.manual_reason = (
                result.review_reason
                or "Value could not be verified."
            )

        if (
            field.validation_status in (
                "manual_entry_required",
                "invalid"
            )
            or (
                field.required_field
                and field.validation_status != "valid"
            )
        ):
            manual_review_required = True

    application.status = "pending_review"

    application.autofill_status = (
        "review_required"
        if manual_review_required
        or not body.resume_uploaded
        else "ready_for_review"
    )

    application.last_error = None

    db.flush()

    return {
        **serializeApplication(application),

        "application_url": application_url,

        "resume_uploaded": body.resume_uploaded,

        "message": (
            "Autofill results saved. "
            "Review and submit the application manually."
        )
    }


@router.post(
"/{application_id}/confirm-submission",
response_model=ApplicationStatusOut
)
def confirm_submission(
    application_id: UUID,
    body: ConfirmSubmissionRequest,
    user_id: UUID = Depends(current_user_id),
    db: Session = Depends(get_db)
):

    application = getLockedApplication(
        application_id,
        user_id,
        db
    )

    # Prevent duplicate submission confirmations.
    if application.submission_status == "submitted":
        return {
            **serializeApplication(application),
            "message": "Submission was already confirmed."
        }

    if (
        application.status not in (
            "pending_review",
            "approved"
        )
        or application.submission_status != "not_submitted"
    ):
        raise HTTPException(
            status_code=409,
            detail="Application is not awaiting submission."
        )

    if application.autofill_status not in (
        "review_required",
        "ready_for_review",
        "completed"
    ):
        raise HTTPException(
            status_code=409,
            detail="Autofill review has not been completed."
        )

    # Record manual submission.
    application.status = "approved"
    application.autofill_status = "completed"
    application.submission_status = "submitted"
    application.submitted_at = datetime.now(timezone.utc)
    application.last_error = None

    db.flush()

    # Schedule the user's next check-in.
    notification_service = NotificationService(
        db,
        no_email_provider
    )

    checkin = notification_service.scheduleAfterSubmission(
        user_id=user_id,
        application_id=application.application_id
    )

    logger.info(
        "Submission confirmed for application %s. "
        "Check-in %s is scheduled for %s.",
        application.application_id,
        checkin.check_in_id,
        checkin.due_date
    )

    return {
        **serializeApplication(application),
        "message": (
            "Manual submission confirmed successfully. "
            "Your follow-up check-in is scheduled."
        )
    }

# ==========================================
# SERIALIZE APPLICATION TRACKING
# ==========================================

def serializeApplicationTracking(application):

    listing = application.listing
    company = listing.company

    return {
        "application_id": application.application_id,

        "listing_id": application.listing_id,

        "job_title": listing.title,

        "company_name": (
            company.name
            if company is not None
            else None
        ),

        "location": listing.location,

        "application_url": listing.application_url,

        "status": application.status,

        "autofill_status": application.autofill_status,

        "submission_status": application.submission_status,

        "created_at": application.created_at,

        "updated_at": application.updated_at,

        "submitted_at": application.submitted_at,

        "last_error": application.last_error
    }

# ==========================================
# LIST USER APPLICATIONS
# ==========================================

@router.get(
    "",
    response_model=ApplicationListOut
)
def list_applications(

    status: Literal[
        "draft",
        "pending_review",
        "approved",
        "discarded"
    ] | None = None,

    submission_status: Literal[
        "not_submitted",
        "submitted",
        "failed"
    ] | None = None,

    limit: int = Query(default=20, ge=1, le=100),

    offset: int = Query(default=0, ge=0),

    user_id: UUID = Depends(current_user_id),

    db: Session = Depends(get_db)
):

    filters = [
        JobApplication.user_id == user_id
    ]

    if status is not None:
        filters.append(
            JobApplication.status == status
        )

    if submission_status is not None:
        filters.append(
            JobApplication.submission_status
            == submission_status
        )

    total = db.scalar(
        select(func.count())
        .select_from(JobApplication)
        .where(*filters)
    ) or 0

    statement = (
        select(JobApplication)
        .options(
            joinedload(JobApplication.listing)
            .joinedload(JobListing.company)
        )
        .where(*filters)
        .order_by(
            JobApplication.updated_at.desc(),
            JobApplication.application_id.desc()
        )
        .offset(offset)
        .limit(limit)
    )

    applications = db.scalars(
        statement
    ).all()

    return {
        "total": total,

        "limit": limit,

        "offset": offset,

        "applications": [
            serializeApplicationTracking(application)
            for application in applications
        ]
    }

# ==========================================
# APPLICATION DASHBOARD SUMMARY
# ==========================================

@router.get(
    "/summary",
    response_model=ApplicationSummaryOut
)
def get_application_summary(

    user_id: UUID = Depends(current_user_id),

    db: Session = Depends(get_db)
):

    statement = (
        select(
            func.count().label(
                "total_applications"
            ),

            func.count().filter(
                JobApplication.submission_status
                == "submitted"
            ).label("submitted"),

            func.count().filter(
                JobApplication.submission_status
                == "not_submitted"
            ).label("not_submitted"),

            func.count().filter(
                JobApplication.status == "draft"
            ).label("drafts"),

            func.count().filter(
                JobApplication.status == "pending_review"
            ).label("pending_review"),

            func.count().filter(
                JobApplication.status == "approved"
            ).label("approved"),

            func.count().filter(
                JobApplication.status == "discarded"
            ).label("discarded"),

            func.count().filter(
                JobApplication.submission_status
                == "failed"
            ).label("failed_submissions"),

            func.count().filter(
                JobApplication.autofill_status == "error"
            ).label("autofill_errors")
        )
        .select_from(JobApplication)
        .where(
            JobApplication.user_id == user_id
        )
    )

    summary = db.execute(
        statement
    ).mappings().one()

    return dict(summary)

# ==========================================
# GET APPLICATION DETAILS
# ==========================================

@router.get(
    "/{application_id}",
    response_model=ApplicationDetailOut
)
def get_application_details(

    application_id: UUID,

    user_id: UUID = Depends(current_user_id),

    db: Session = Depends(get_db)
):

    application = getApplication(
        application_id,
        user_id,
        db
    )

    tracking = serializeApplicationTracking(
        application
    )

    progress = serializeApplication(
        application
    )

    resume_field = next(
        (
            field
            for field in application.fields
            if field.external_field_key == "resume"
            and field.field_type == "file"
        ),
        None
    )

    resume_uploaded = None

    if (
        resume_field is not None
        and application.autofill_status in (
            "review_required",
            "ready_for_review",
            "completed"
        )
    ):
        resume_uploaded = (
            resume_field.validation_status == "valid"
        )

    return {
        **tracking,

        "resume_uploaded": resume_uploaded,

        "total_fields": progress["total_fields"],

        "populated_fields": progress["populated_fields"],

        "verified_fields": progress["verified_fields"],

        "manual_review_count": progress[
            "manual_review_count"
        ]
    }