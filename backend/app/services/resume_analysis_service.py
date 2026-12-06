
from pydantic import BaseModel

from app.prompts.resume_analysis_prompt import (
    analyze_resume_prompt,
    compare_requirements_prompt
)

from app.prompts.schema import (
    ResumeAnalysisResponse,
    JobMatchResponse
)

from .job_extraction_service import JobExtractionService


class ResumeAnalysisService:

    def __init__(self):
        self.job_extraction_service = JobExtractionService()

    RESUME_WEIGHTS = {
        "completeness": 0.15,
        "clarity": 0.20,
        "experience_quality": 0.25,
        "skills_presentation": 0.20,
        "achievements": 0.20
    }

    REQUIREMENT_WEIGHTS = {
        "required": 3,
        "preferred": 1,
        "unspecified": 1
    }

    MATCH_VALUES = {
        "matched": 1.0,
        "partially_matched": 0.5,
        "not_demonstrated": 0.0
    }


    def normalizeInput(self, data):

        if isinstance(data, BaseModel):
            return data.model_dump(mode="json")

        if isinstance(data, dict):
            return data

        raise TypeError(
            "Expected a dictionary or Pydantic model."
        )


    def resolveJobListing(self, job_listing):
        if isinstance(job_listing, str):

            return self.job_extraction_service.extractJob(
                job_listing
            )

        return self.normalizeInput(job_listing)

    # ==============================================
    # GENERAL RESUME ANALYSIS
    # ==============================================

    def analyzeResume(self, user_profile):

        user_profile = self.normalizeInput(
            user_profile
        )

        result = analyze_resume_prompt(
            user_profile
        )

        if not isinstance(
            result,
            ResumeAnalysisResponse
        ):
            result = ResumeAnalysisResponse.model_validate(
                result
            )

        scores = result.scores.model_dump()

        overall_score = sum(
            scores[category] * weight
            for category, weight
            in self.RESUME_WEIGHTS.items()
        )

        return {
            "overall_score": round(overall_score, 2),
            "summary": result.summary,
            "category_scores": scores,
            "strengths": result.strengths,
            "weaknesses": [
                weakness.model_dump()
                for weakness in result.weaknesses
            ],
            "missing_information":
                result.missing_information,
            "improvements": result.improvements
        }


    # ==============================================
    # JOB MATCH SCORE
    # ==============================================

    def calculateMatchScore(self, requirements):

        earned_points = 0
        possible_points = 0

        for requirement in requirements:

            if requirement.status == "not_assessable":
                continue

            weight = self.REQUIREMENT_WEIGHTS[
                requirement.importance
            ]

            match_value = self.MATCH_VALUES[
                requirement.status
            ]

            earned_points += weight * match_value
            possible_points += weight

        if possible_points == 0:
            return None

        return round(
            (earned_points / possible_points) * 100,
            2
        )


    # ==============================================
    # COMPARE RESUME AGAINST JOB REQUIREMENTS
    # ==============================================

    def compareRequirements(
        self,
        user_profile,
        job_listing
    ):

        user_profile = self.normalizeInput(
            user_profile
        )

        job_listing = self.resolveJobListing(job_listing)

        result = compare_requirements_prompt(
            user_profile,
            job_listing
        )

        if not isinstance(result, JobMatchResponse):
            result = JobMatchResponse.model_validate(
                result
            )

        requirements = result.requirements

        overall_score = self.calculateMatchScore(
            requirements
        )

        required = [
            requirement
            for requirement in requirements
            if requirement.importance == "required"
        ]

        preferred = [
            requirement
            for requirement in requirements
            if requirement.importance == "preferred"
        ]

        return {
            "overall_score": overall_score,

            "required_score":
                self.calculateMatchScore(required),

            "preferred_score":
                self.calculateMatchScore(preferred),

            "summary": result.summary,

            "strengths": result.strengths,

            "matched_requirements": [
                item.model_dump()
                for item in requirements
                if item.status == "matched"
            ],

            "partially_matched_requirements": [
                item.model_dump()
                for item in requirements
                if item.status == "partially_matched"
            ],

            "missing_requirements": [
                item.model_dump()
                for item in requirements
                if item.status == "not_demonstrated"
            ],

            "unassessed_requirements": [
                item.model_dump()
                for item in requirements
                if item.status == "not_assessable"
            ],

            "skill_gaps": [
                gap.model_dump()
                for gap in result.skill_gaps
            ],

            "improvements": result.improvements
        }


    # ==============================================
    # IDENTIFY SKILL GAPS
    # ==============================================

    def identifySkillGaps(
        self,
        user_profile,
        job_listing,
        comparison=None
    ):

        if comparison is None:
            comparison = self.compareRequirements(
                user_profile,
                job_listing
            )

        priority_order = {
            "high": 0,
            "medium": 1,
            "low": 2
        }

        skill_gaps = sorted(
            comparison["skill_gaps"],
            key=lambda gap: priority_order[
                gap["priority"]
            ]
        )

        return {
            "total_gaps": len(skill_gaps),

            "high_priority": [
                gap for gap in skill_gaps
                if gap["priority"] == "high"
            ],

            "medium_priority": [
                gap for gap in skill_gaps
                if gap["priority"] == "medium"
            ],

            "low_priority": [
                gap for gap in skill_gaps
                if gap["priority"] == "low"
            ]
        }


    # ==============================================
    # SUGGEST IMPROVEMENTS
    # ==============================================

    def suggestImprovements(
        self,
        skill_gaps,
        resume_analysis=None,
        comparison=None
    ):

        general_improvements = []
        job_specific_improvements = []
        skill_improvements = []

        if resume_analysis is not None:
            general_improvements = (
                resume_analysis["improvements"]
            )

        if comparison is not None:
            job_specific_improvements = (
                comparison["improvements"]
            )

        for priority in [
            "high_priority",
            "medium_priority",
            "low_priority"
        ]:

            for gap in skill_gaps.get(priority, []):

                skill_improvements.append({
                    "skill": gap["skill"],
                    "priority": gap["priority"],
                    "recommendation":
                        gap["recommendation"]
                })

        return {
            "general_resume_improvements":
                general_improvements,

            "job_specific_improvements":
                job_specific_improvements,

            "skill_development":
                skill_improvements
        }


    # ==============================================
    # COMPLETE ANALYSIS PIPELINE
    # ==============================================

    def run(
        self,
        user_profile,
        job_listing=None
    ):

        print("Analyzing general resume quality...")

        resume_analysis = self.analyzeResume(
            user_profile
        )

        # Job comparison is optional
        if job_listing is None:

            return {
                "resume_analysis": resume_analysis
            }

        print("Comparing resume against job requirements...")

        comparison = self.compareRequirements(
            user_profile,
            job_listing
        )

        print("Identifying skill gaps...")

        skill_gaps = self.identifySkillGaps(
            user_profile,
            job_listing,
            comparison=comparison
        )

        print("Preparing recommendations...")

        improvements = self.suggestImprovements(
            skill_gaps,
            resume_analysis=resume_analysis,
            comparison=comparison
        )

        return {
            "resume_analysis": resume_analysis,
            "job_match": comparison,
            "skill_gaps": skill_gaps,
            "recommendations": improvements
        }
