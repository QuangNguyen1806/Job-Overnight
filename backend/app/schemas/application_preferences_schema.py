from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class WorkAuthorizationPrefs(BaseModel):
    model_config = ConfigDict(extra="ignore")

    country: str | None = None
    legally_authorized_to_work: bool | None = None
    requires_sponsorship_now: bool | None = None
    requires_sponsorship_in_future: bool | None = None
    visa_status: str | None = None
    visa_expires: str | None = None


class WorkArrangementPrefs(BaseModel):
    model_config = ConfigDict(extra="ignore")

    remote: bool | None = None
    hybrid: bool | None = None
    on_site: bool | None = None
    willing_to_relocate: bool | None = None
    willing_to_travel: bool | None = None
    max_travel_percentage: int | None = Field(default=None, ge=0, le=100)
    able_to_commute: bool | None = None


class CompensationPrefs(BaseModel):
    model_config = ConfigDict(extra="ignore")

    currency: str | None = None
    desired_annual_salary: int | None = Field(default=None, ge=0)
    minimum_annual_salary: int | None = Field(default=None, ge=0)
    salary_negotiable: bool | None = None


class AvailabilityPrefs(BaseModel):
    model_config = ConfigDict(extra="ignore")

    available_start_date: str | None = None
    start_date_flexible: bool | None = None
    notice_period: str | None = None
    available_full_time: bool | None = None
    available_part_time: bool | None = None


class ContactPrefs(BaseModel):
    model_config = ConfigDict(extra="ignore")

    preferred_contact_method: str | None = None
    best_time_to_contact: str | None = None
    text_messages_ok: bool | None = None
    phone_type: str | None = None
    preferred_name: str | None = None
    pronouns: str | None = None
    timezone: str | None = None


class ApplicationSourcePrefs(BaseModel):
    model_config = ConfigDict(extra="ignore")

    source: str | None = None
    source_details: str | None = None


class QualificationsPrefs(BaseModel):
    model_config = ConfigDict(extra="ignore")

    years_of_professional_experience: int | None = Field(default=None, ge=0)
    highest_education_level: str | None = None
    currently_enrolled: bool | None = None


class BackgroundPrefs(BaseModel):
    model_config = ConfigDict(extra="ignore")

    took_sat: bool | None = None
    took_act: bool | None = None
    took_gre: bool | None = None
    has_graduate_degree: bool | None = None
    has_doctorate: bool | None = None
    security_clearance: Literal[
        "none",
        "active",
        "expired",
        "prefer_not_to_say",
    ] | None = None
    can_perform_essential_functions: bool | None = None
    has_drivers_license: bool | None = None
    years_experience_by_skill: dict[str, int] = Field(default_factory=dict)


class AdditionalInformationPrefs(BaseModel):
    model_config = ConfigDict(extra="ignore")

    portfolio_url: str | None = None
    cover_letter_template: str | None = None
    references_available: bool | None = None
    over_18: bool | None = None


class ApplicationPreferences(BaseModel):
    model_config = ConfigDict(extra="ignore")

    preferred_job_titles: list[str] = Field(default_factory=list)
    preferred_employment_types: list[str] = Field(default_factory=list)
    preferred_locations: list[str] = Field(default_factory=list)

    work_authorization: WorkAuthorizationPrefs | None = None
    work_arrangement: WorkArrangementPrefs | None = None
    compensation: CompensationPrefs | None = None
    availability: AvailabilityPrefs | None = None
    contact: ContactPrefs | None = None
    application_source: ApplicationSourcePrefs | None = None
    qualifications: QualificationsPrefs | None = None
    background: BackgroundPrefs | None = None
    additional_information: AdditionalInformationPrefs | None = None


class SupplementalFieldOut(BaseModel):
    path: str
    label: str
    field_type: Literal[
        "text",
        "date",
        "number",
        "boolean",
        "select",
        "textarea",
        "skills_map",
    ]
    help_text: str | None = None
    optional: bool = True
    options: list[str] | None = None


class SupplementalSectionOut(BaseModel):
    id: str
    title: str
    description: str | None = None
    fields: list[SupplementalFieldOut]


class SupplementalFormOut(BaseModel):
    intro: str
    sections: list[SupplementalSectionOut]


def preferences_from_extracted(extracted: dict[str, Any]) -> dict[str, Any]:
    raw = extracted.get("application_preferences")
    if not isinstance(raw, dict):
        return {}
    return ApplicationPreferences.model_validate(raw).model_dump(
        mode="json",
        exclude_none=False,
    )


def load_questions_intro() -> str:
    path = (
        Path(__file__).resolve().parent.parent
        / "services"
        / "questions_to_ask.txt"
    )
    if not path.is_file():
        return (
            "Answer what you can once here. Leave anything blank "
            "and the autofill will ask you on the employer form."
        )

    lines = path.read_text(encoding="utf-8").splitlines()
    body: list[str] = []
    for line in lines[1:]:
        stripped = line.strip()
        if not stripped:
            if body:
                break
            continue
        body.append(stripped)

    return " ".join(body)


SUPPLEMENTAL_FORM_SECTIONS: list[SupplementalSectionOut] = [
    SupplementalSectionOut(
        id="work_authorization",
        title="Work authorization",
        description=(
            "Used for legally authorized to work and sponsorship "
            "questions. You can change this any time."
        ),
        fields=[
            SupplementalFieldOut(
                path="work_authorization.country",
                label="Country for work authorization",
                field_type="text",
            ),
            SupplementalFieldOut(
                path="work_authorization.legally_authorized_to_work",
                label="Legally authorized to work now",
                field_type="boolean",
                help_text="If you skip this, the field stays blank on applications.",
            ),
            SupplementalFieldOut(
                path="work_authorization.requires_sponsorship_now",
                label="Need employer sponsorship now",
                field_type="boolean",
            ),
            SupplementalFieldOut(
                path="work_authorization.requires_sponsorship_in_future",
                label="May need sponsorship later",
                field_type="boolean",
            ),
            SupplementalFieldOut(
                path="work_authorization.visa_status",
                label="Visa or status (optional)",
                field_type="text",
            ),
            SupplementalFieldOut(
                path="work_authorization.visa_expires",
                label="Visa expiry date",
                field_type="date",
            ),
        ],
    ),
    SupplementalSectionOut(
        id="availability",
        title="Work setup and availability",
        description=None,
        fields=[
            SupplementalFieldOut(
                path="availability.available_start_date",
                label="Earliest start date",
                field_type="date",
            ),
            SupplementalFieldOut(
                path="availability.start_date_flexible",
                label="Start date is flexible",
                field_type="boolean",
            ),
            SupplementalFieldOut(
                path="availability.notice_period",
                label="Notice period at current job",
                field_type="text",
                help_text='Example: "Two weeks" or "Not currently employed".',
            ),
            SupplementalFieldOut(
                path="work_arrangement.remote",
                label="Open to remote work",
                field_type="boolean",
            ),
            SupplementalFieldOut(
                path="work_arrangement.hybrid",
                label="Open to hybrid work",
                field_type="boolean",
            ),
            SupplementalFieldOut(
                path="work_arrangement.on_site",
                label="Open to on-site work",
                field_type="boolean",
            ),
            SupplementalFieldOut(
                path="work_arrangement.willing_to_relocate",
                label="Willing to relocate",
                field_type="boolean",
            ),
            SupplementalFieldOut(
                path="work_arrangement.willing_to_travel",
                label="Willing to travel",
                field_type="boolean",
            ),
            SupplementalFieldOut(
                path="work_arrangement.max_travel_percentage",
                label="Maximum travel (percent)",
                field_type="number",
            ),
            SupplementalFieldOut(
                path="preferred_employment_types",
                label="Employment types wanted",
                field_type="text",
                help_text="Comma-separated: Full-time, Part-time, Contract, Internship.",
            ),
            SupplementalFieldOut(
                path="preferred_locations",
                label="Preferred locations",
                field_type="text",
                help_text="Comma-separated cities or regions, or Remote.",
            ),
        ],
    ),
    SupplementalSectionOut(
        id="compensation",
        title="Compensation",
        description="Optional. Leave blank to answer per application.",
        fields=[
            SupplementalFieldOut(
                path="compensation.currency",
                label="Currency",
                field_type="text",
            ),
            SupplementalFieldOut(
                path="compensation.desired_annual_salary",
                label="Desired annual salary",
                field_type="number",
            ),
            SupplementalFieldOut(
                path="compensation.minimum_annual_salary",
                label="Minimum acceptable salary",
                field_type="number",
            ),
            SupplementalFieldOut(
                path="compensation.salary_negotiable",
                label="Salary is negotiable",
                field_type="boolean",
            ),
        ],
    ),
    SupplementalSectionOut(
        id="contact",
        title="Contact and logistics",
        fields=[
            SupplementalFieldOut(
                path="contact.preferred_name",
                label="Preferred first name or nickname",
                field_type="text",
            ),
            SupplementalFieldOut(
                path="contact.pronouns",
                label="Pronouns (optional)",
                field_type="text",
            ),
            SupplementalFieldOut(
                path="contact.timezone",
                label="Time zone",
                field_type="text",
            ),
            SupplementalFieldOut(
                path="contact.preferred_contact_method",
                label="Preferred contact method",
                field_type="select",
                options=["Email", "Phone", "Text"],
            ),
            SupplementalFieldOut(
                path="contact.best_time_to_contact",
                label="Best time to reach you",
                field_type="text",
            ),
            SupplementalFieldOut(
                path="contact.phone_type",
                label="Phone type",
                field_type="select",
                options=["Mobile", "Home"],
            ),
            SupplementalFieldOut(
                path="contact.text_messages_ok",
                label="Text messages are okay",
                field_type="boolean",
            ),
        ],
    ),
    SupplementalSectionOut(
        id="application_source",
        title="Application history and sourcing",
        fields=[
            SupplementalFieldOut(
                path="application_source.source",
                label='Default for "How did you hear about us?"',
                field_type="select",
                options=[
                    "Job Board",
                    "Referral",
                    "Company website",
                    "Career fair",
                    "Other",
                ],
            ),
            SupplementalFieldOut(
                path="application_source.source_details",
                label="Details (for example LinkedIn)",
                field_type="text",
            ),
        ],
    ),
    SupplementalSectionOut(
        id="education_background",
        title="Education and eligibility basics",
        fields=[
            SupplementalFieldOut(
                path="qualifications.currently_enrolled",
                label="Currently enrolled in school",
                field_type="boolean",
            ),
            SupplementalFieldOut(
                path="qualifications.highest_education_level",
                label="Highest education level",
                field_type="text",
            ),
            SupplementalFieldOut(
                path="qualifications.years_of_professional_experience",
                label="Years of professional experience",
                field_type="number",
            ),
            SupplementalFieldOut(
                path="background.took_sat",
                label="Took the SAT",
                field_type="boolean",
            ),
            SupplementalFieldOut(
                path="background.took_act",
                label="Took the ACT",
                field_type="boolean",
            ),
            SupplementalFieldOut(
                path="background.took_gre",
                label="Took the GRE",
                field_type="boolean",
            ),
            SupplementalFieldOut(
                path="background.security_clearance",
                label="Security clearance",
                field_type="select",
                options=[
                    "none",
                    "active",
                    "expired",
                    "prefer_not_to_say",
                ],
            ),
            SupplementalFieldOut(
                path="background.can_perform_essential_functions",
                label="Can perform essential job functions with or without accommodation",
                field_type="boolean",
            ),
            SupplementalFieldOut(
                path="background.has_drivers_license",
                label="Has a driver's license or reliable transportation",
                field_type="boolean",
            ),
            SupplementalFieldOut(
                path="additional_information.over_18",
                label="At least 18 years old",
                field_type="boolean",
            ),
        ],
    ),
    SupplementalSectionOut(
        id="links",
        title="Links and materials",
        fields=[
            SupplementalFieldOut(
                path="preferred_job_titles",
                label="Job titles you are targeting",
                field_type="text",
                help_text="Comma-separated list.",
            ),
            SupplementalFieldOut(
                path="additional_information.portfolio_url",
                label="Default portfolio or website link",
                field_type="text",
            ),
            SupplementalFieldOut(
                path="additional_information.cover_letter_template",
                label="Default cover letter paragraph",
                field_type="textarea",
            ),
            SupplementalFieldOut(
                path="additional_information.references_available",
                label="References available on request",
                field_type="boolean",
            ),
            SupplementalFieldOut(
                path="background.years_experience_by_skill",
                label="Years of experience by skill",
                field_type="skills_map",
                help_text='One skill per line, format: Python: 3',
            ),
        ],
    ),
]