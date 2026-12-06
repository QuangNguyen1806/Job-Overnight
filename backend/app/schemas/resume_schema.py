
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field

from app.prompts.schema import Resume


# ==========================================
# REQUEST SCHEMAS
# ==========================================

class StoredComparisonRequest(BaseModel):

    job_listing: str | dict[str, Any]


# ==========================================
# STORED RESUME RESPONSE
# ==========================================

class StoredResumeOut(BaseModel):

    profile_id: UUID

    profile: Resume


# ==========================================
# GENERAL RESUME ANALYSIS RESPONSE
# ==========================================

class ResumeAnalysisOut(BaseModel):

    overall_score: float = Field(ge=0, le=100)

    summary: str

    category_scores: dict[str, float]

    strengths: list[str]

    weaknesses: list[dict[str, Any]]

    missing_information: list[str]

    improvements: list[Any]


# ==========================================
# JOB COMPARISON RESPONSE
# ==========================================

class JobComparisonOut(BaseModel):

    overall_score: float | None = Field(
        ge=0, le=100
    )

    required_score: float | None = Field(
        ge=0, le=100
    )

    preferred_score: float | None = Field(
        ge=0, le=100
    )

    summary: str

    strengths: list[str]

    matched_requirements: list[dict[str, Any]]

    partially_matched_requirements: list[dict[str, Any]]

    missing_requirements: list[dict[str, Any]]

    unassessed_requirements: list[dict[str, Any]]

    skill_gaps: list[dict[str, Any]]

    improvements: list[Any]


# ==========================================
# SKILL GAP RESPONSE
# ==========================================

class SkillGapsOut(BaseModel):

    total_gaps: int

    high_priority: list[dict[str, Any]]

    medium_priority: list[dict[str, Any]]

    low_priority: list[dict[str, Any]]


# ==========================================
# RECOMMENDATIONS RESPONSE
# ==========================================

class RecommendationsOut(BaseModel):

    general_resume_improvements: list[Any]

    job_specific_improvements: list[Any]

    skill_development: list[dict[str, Any]]


# ==========================================
# FULL ANALYSIS RESPONSE
# ==========================================

class FullAnalysisOut(BaseModel):

    resume_analysis: ResumeAnalysisOut

    job_match: JobComparisonOut | None = None

    skill_gaps: SkillGapsOut | None = None

    recommendations: RecommendationsOut | None = None


# ==========================================
# TAILORED RESUME RESPONSE
# ==========================================

class TailoredResumeOut(BaseModel):

    tailored_resume: str

    highlighted_skills: list[str]

    highlighted_experience: list[str]

    status: str
