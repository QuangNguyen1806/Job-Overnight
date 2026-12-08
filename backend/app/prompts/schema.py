
from pydantic import BaseModel, Field
from typing import Literal

from app.schemas.application_preferences_schema import ApplicationPreferences


# ==================================================
# STANDARDIZED TYPES
# ==================================================

DegreeLevel = Literal[
    "High School",
    "Associate's Degree",
    "Bachelor's Degree",
    "Master's Degree",
    "Doctorate",
    "Certificate",
    "Other"
]


EmploymentType = Literal[
    "Full-time",
    "Part-time",
    "Internship",
    "Contract",
    "Freelance",
    "Other"
]


# ==================================================
# ADDRESS
# ==================================================

class Address(BaseModel):

    street_address: str | None = Field(
        description="Street address only if explicitly stated."
    )

    city: str | None

    state: str | None = Field(
        description="Full state or region name when unambiguous."
    )

    zip_code: str | None

    country: str | None = Field(
        description="Country if explicitly stated or unambiguous."
    )


# ==================================================
# EDUCATION
# ==================================================

class Education(BaseModel):

    institution: str = Field(
        description="Institution name exactly as written."
    )

    degree: DegreeLevel | None = Field(
        description="Normalized degree level."
    )

    degree_title: str | None = Field(
        description="Original degree title exactly as written."
    )

    field_of_study: str | None

    start_date: str | None = Field(
        description="YYYY-MM or YYYY. Never invent dates."
    )

    end_date: str | None = Field(
        description="YYYY-MM or YYYY, including expected graduation."
    )

    currently_enrolled: bool | None = Field(
        description="True if ongoing, false if completed, "
                    "null if unclear."
    )

    gpa: str | None = Field(
        description="GPA exactly as written. Never calculate."
    )

    coursework: list[str]

    honors: list[str]


# ==================================================
# WORK EXPERIENCE
# ==================================================

class Experience(BaseModel):

    company: str

    position: str = Field(
        description="Job title exactly as written."
    )

    employment_type: EmploymentType | None = Field(
        description="Only if stated or unambiguous from the title."
    )

    location: str | None

    start_date: str | None = Field(
        description="YYYY-MM or YYYY."
    )

    end_date: str | None = Field(
        description="YYYY-MM or YYYY. Null for current employment."
    )

    currently_employed: bool | None = Field(
        description="True if current, false if ended, "
                    "null if unclear."
    )

    responsibilities: list[str] = Field(
        description="Responsibilities copied as written."
    )

    achievements: list[str] = Field(
        description="Achievements and measurable results "
                    "copied as written."
    )

    technologies: list[str] = Field(
        description="Technologies explicitly associated with this role."
    )


# ==================================================
# PROJECTS
# ==================================================

class Project(BaseModel):

    name: str

    description: str | None

    technologies: list[str]

    responsibilities: list[str]

    achievements: list[str]

    url: str | None = Field(
        description="Project URL only if present in the resume."
    )


# ==================================================
# CERTIFICATIONS
# ==================================================

class Certification(BaseModel):

    name: str

    issuer: str | None

    date: str | None = Field(
        description="YYYY-MM or YYYY."
    )

    expires: str | None = Field(
        description="Expiration date if explicitly stated."
    )

    credential_url: str | None


# ==================================================
# LANGUAGES
# ==================================================

class LanguageSkill(BaseModel):

    language: str

    proficiency: str | None = Field(
        description="Proficiency exactly as stated. "
                    "Never infer proficiency."
    )


# ==================================================
# AWARDS
# ==================================================

class Award(BaseModel):

    name: str

    issuer: str | None

    date: str | None


# ==================================================
# EXTRACURRICULAR ACTIVITIES
# ==================================================

class Activity(BaseModel):

    organization: str

    role: str | None

    start_date: str | None

    end_date: str | None


# ==================================================
# COMPLETE RESUME
# ==================================================

class Resume(BaseModel):

    # Personal information

    name: str | None = Field(
        description="Full name exactly as written in the resume."
    )

    first_name: str | None = Field(
        description="Given name if unambiguous."
    )

    middle_name: str | None

    last_name: str | None = Field(
        description="Family name if unambiguous."
    )

    email: str | None

    phone: str | None

    phone_region: str | None = Field(
        description="ISO 3166-1 alpha-2 phone region, "
                    "such as US, KE or GB."
    )

    phone_country_code: str | None = Field(
        description="International dialing code, "
                    "such as +1, +254 or +44."
    )

    # Address information

    location: str | None = Field(
        description="Original location line from the resume."
    )

    address: Address

    # Professional links

    linkedin: str | None

    github: str | None

    portfolio: str | None

    # Professional information

    professional_summary: str | None = Field(
        description="Existing resume summary. Do not generate one."
    )

    education: list[Education]

    experience: list[Experience]

    projects: list[Project]

    # Skills

    technical_skills: list[str] = Field(
        description="All explicitly mentioned technical skills."
    )

    soft_skills: list[str] = Field(
        description="Only explicitly mentioned soft skills."
    )

    # Additional information

    certifications: list[Certification]

    languages: list[LanguageSkill]

    awards: list[Award]

    activities: list[Activity]

    # Answers to common application questions that are not on the resume.
    application_preferences: ApplicationPreferences = Field(
        default_factory=ApplicationPreferences,
    )


# ==================================================
# AUTOFILL RESPONSE
# ==================================================

class FieldAnswer(BaseModel):

    field_id: str

    answer: str | None

    status: Literal[
        "autofill",
        "manual_entry_required",
        "skip"
    ]

    reason: str


class AutofillResponse(BaseModel):

    fields: list[FieldAnswer]



# ==================================================
# RESUME ANALYSIS SCHEMA
# ==================================================

class ResumeWeakness(BaseModel):
    section: str
    issue: str
    severity: Literal["low", "medium", "high"]
    recommendation: str


class ResumeQualityScores(BaseModel):
    completeness: int = Field(ge=0, le=100)
    clarity: int = Field(ge=0, le=100)
    experience_quality: int = Field(ge=0, le=100)
    skills_presentation: int = Field(ge=0, le=100)
    achievements: int = Field(ge=0, le=100)


class ResumeAnalysisResponse(BaseModel):
    summary: str
    scores: ResumeQualityScores
    strengths: list[str]
    weaknesses: list[ResumeWeakness]
    missing_information: list[str]
    improvements: list[str]


# ==================================================
# JOB REQUIREMENT COMPARISON
# ==================================================

class RequirementMatch(BaseModel):
    requirement: str

    category: Literal[
        "technical_skill",
        "soft_skill",
        "education",
        "experience",
        "certification",
        "other"
    ]

    importance: Literal[
        "required",
        "preferred",
        "unspecified"
    ]

    status: Literal[
        "matched",
        "partially_matched",
        "not_demonstrated",
        "not_assessable"
    ]

    evidence: str | None
    explanation: str


class SkillGap(BaseModel):
    skill: str

    priority: Literal[
        "high",
        "medium",
        "low"
    ]

    gap_type: Literal[
        "not_demonstrated",
        "insufficient_evidence"
    ]

    explanation: str
    recommendation: str


class JobMatchResponse(BaseModel):
    summary: str
    requirements: list[RequirementMatch]
    strengths: list[str]
    skill_gaps: list[SkillGap]
    improvements: list[str]


# ==================================================
# RESUME TAILORING
# ==================================================

class TailoredResumeResponse(BaseModel):

    tailored_resume: str = Field(
        description="The tailored resume as plain text, one line per "
                    "resume line. Every line must be copied verbatim "
                    "from the original resume. Lines may be reordered "
                    "or omitted, never reworded or invented."
    )

    highlighted_skills: list[str] = Field(
        description="Required job skills that the original resume "
                    "explicitly demonstrates."
    )

    highlighted_experience: list[str] = Field(
        description="Original resume lines, copied verbatim, that are "
                    "most relevant to the job."
    )


# ==================================================
# COMPANY SCORE
# ==================================================

class CompanyCategoryScores(BaseModel):
    # None when there is nothing to judge that category on.
    culture: int | None = Field(ge=0, le=100)
    compensation_benefits: int | None = Field(ge=0, le=100)
    work_life_balance: int | None = Field(ge=0, le=100)
    career_growth: int | None = Field(ge=0, le=100)
    stability_reputation: int | None = Field(ge=0, le=100)


class CompanyScoreResponse(BaseModel):
    company_score: int | None = Field(
        ge=0, le=100,
        description="Overall 0-100 score, or null when there is too little information to judge."
    )
    confidence: Literal["low", "medium", "high"]
    categories: CompanyCategoryScores
    summary: str
    concerns: list[str]
