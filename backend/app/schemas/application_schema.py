
from typing import Any, Literal

from pydantic import BaseModel


class ApplicationFieldOut(BaseModel):

    field_id: str

    field_name: str

    type: str | None = None

    role: str | None = None

    required_field: bool

    options: list[str] = []

    typeahead: bool = False

    value: Any = None

    validation_status: Literal[
        "pending",
        "valid",
        "invalid",
        "manual_entry_required"
    ]

    review_reason: str | None = None


class AutofillOut(BaseModel):

    application_id: str

    application_url: str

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

    resume_uploaded: bool = False

    total_fields: int = 0

    populated_fields: int = 0

    verified_fields: int = 0

    manual_review_count: int = 0

    fields: list[ApplicationFieldOut] = []

    browser_session_active: bool = False

    message: str | None = None


class ApplicationStatusOut(BaseModel):

    application_id: str

    status: str

    autofill_status: str

    submission_status: str

    resume_uploaded: bool

    total_fields: int

    populated_fields: int

    verified_fields: int

    manual_review_count: int

    browser_session_active: bool

    message: str | None = None


class ApplicationFieldsOut(BaseModel):

    application_id: str

    fields: list[ApplicationFieldOut]
