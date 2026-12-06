
from typing import Any, Literal
from uuid import UUID
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict, model_validator


class ApplicationFieldOut(BaseModel):

    field_id: str

    field_name: str

    type: str | None = None

    role: str | None = None

    required_field: bool

    options: list[str] = Field(default_factory=list)

    typeahead: bool | None = None

    value: Any = None

    validation_status: Literal[
        "pending",
        "valid",
        "invalid",
        "manual_entry_required"
    ]

    review_reason: str | None = None


class ApplicationStatusOut(BaseModel):

    application_id: UUID

    listing_id: UUID

    status: Literal[
        "draft",
        "pending_review",
        "approved",
        "discarded"
    ]

    autofill_status: Literal[
        "not_started",
        "form_detected",
        "data_retrieved",
        "mapping_fields",
        "populating_form",
        "review_required",
        "ready_for_review",
        "completed",
        "error"
    ]

    submission_status: Literal[
        "not_submitted",
        "submitted",
        "failed"
    ]

    resume_uploaded: bool | None = None

    total_fields: int = 0

    populated_fields: int = 0

    verified_fields: int = 0

    manual_review_count: int = 0

    browser_session_active: bool = False

    last_error: str | None = None

    message: str | None = None


class AutofillOut(ApplicationStatusOut):

    application_url: str

    fields: list[ApplicationFieldOut] = Field(
        default_factory=list
    )


class ApplicationFieldsOut(BaseModel):

    application_id: UUID

    fields: list[ApplicationFieldOut] = Field(
        default_factory=list
    )



class ExtensionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")


class PrepareApplicationRequest(ExtensionRequest):
    listing_id: UUID


class ManualAutofillApprovalRequest(ExtensionRequest):
    listing_id: UUID

    acknowledged: Literal[True]

    reviewed_evaluation: dict[str, Any]

    reviewed_labor: dict[str, Any] | None = None


class PreparedApplicationOut(ApplicationStatusOut):
    application_url: str


class DetectedFieldIn(ExtensionRequest):
    id: str = Field(min_length=1, max_length=255)
    name: str | None = Field(default=None, max_length=255)

    tag: Literal["input", "textarea", "select"]

    type: str | None = Field(default=None, max_length=50)
    role: str | None = Field(default=None, max_length=50)

    label: str | None = Field(default=None, max_length=2000)
    group_label: str | None = Field(default=None, max_length=2000)
    placeholder: str | None = Field(default=None, max_length=500)
    autocomplete: str | None = Field(default=None, max_length=100)

    required: bool = False

    options: list[
        str
    ] = Field(default_factory=list, max_length=500)

    typeahead: bool = False


class MapFieldsRequest(ExtensionRequest):
    application_url: str = Field(max_length=2048)

    fields: list[DetectedFieldIn] = Field(
        min_length=1,
        max_length=200
    )

    @model_validator(mode="after")
    def validate_field_ids(self):
        ids = [field.id for field in self.fields]

        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate field IDs are not allowed.")

        if any(
            len(option) > 1000
            for field in self.fields
            for option in field.options
        ):
            raise ValueError("Dropdown option is too long.")

        return self


class MapFieldsOut(BaseModel):
    application_id: UUID

    mapped_fields: dict[str, Any]

    unmapped_field_ids: list[str]

    manual_review_field_ids: list[str]


class ExtensionFieldResult(ExtensionRequest):
    field_id: str = Field(min_length=1, max_length=255)

    value: str | None = Field(
        default=None,
        max_length=10000
    )

    validation_status: Literal[
        "pending",
        "valid",
        "invalid",
        "manual_entry_required"
    ]

    review_reason: str | None = Field(
        default=None,
        max_length=500
    )


class SaveAutofillResultsRequest(ExtensionRequest):
    application_url: str = Field(max_length=2048)

    resume_uploaded: bool

    fields: list[ExtensionFieldResult] = Field(
        min_length=1,
        max_length=200
    )

    @model_validator(mode="after")
    def validate_field_ids(self):
        ids = [field.field_id for field in self.fields]

        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate field IDs are not allowed.")

        return self


class ConfirmSubmissionRequest(ExtensionRequest):
    confirmed: Literal[True]

class ApplicationTrackingOut(BaseModel):
    application_id: UUID
    listing_id: UUID

    job_title: str
    company_name: str | None = None
    location: str | None = None
    application_url: str | None = None

    status: Literal[
        "draft",
        "pending_review",
        "approved",
        "discarded"
    ]

    autofill_status: Literal[
        "not_started",
        "form_detected",
        "data_retrieved",
        "mapping_fields",
        "populating_form",
        "review_required",
        "ready_for_review",
        "completed",
        "error"
    ]

    submission_status: Literal[
        "not_submitted",
        "submitted",
        "failed"
    ]

    created_at: datetime
    updated_at: datetime
    submitted_at: datetime | None = None

    last_error: str | None = None


class ApplicationListOut(BaseModel):
    total: int
    limit: int
    offset: int

    applications: list[ApplicationTrackingOut] = Field(
        default_factory=list
    )


class ApplicationSummaryOut(BaseModel):
    total_applications: int = 0
    submitted: int = 0
    not_submitted: int = 0
    drafts: int = 0
    pending_review: int = 0
    approved: int = 0
    discarded: int = 0
    failed_submissions: int = 0
    autofill_errors: int = 0


class ApplicationDetailOut(ApplicationTrackingOut):
    resume_uploaded: bool | None = None
    total_fields: int = 0
    populated_fields: int = 0
    verified_fields: int = 0
    manual_review_count: int = 0