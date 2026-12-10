from types import SimpleNamespace as N
from unittest.mock import MagicMock, patch
from uuid import uuid4

from app.services.evaluation_cache_service import (
    evaluation_inputs_fingerprint,
    load_or_compute_evaluation,
)
from app.services.match_evaluation_service import MatchEvaluationService


def _fixtures():
    profile = N(
        skills=["python"],
        work_experience=[],
        projects=[],
        extracted_data={},
    )
    listing = N(
        required_skills=["python"],
        salary=100_000,
        company=N(state="CA", company_id=1),
        location="Remote",
        title="Engineer",
        description="Remote role",
        company_id=1,
        application_url="https://example.com/apply",
    )
    criteria = N(
        minimum_match_score=50,
        minimum_salary=80_000,
        work_preference={},
        mandatory_requirements=[],
    )
    return profile, listing, criteria


class CountingCompanyService:
    def __init__(self):
        self.calls = 0

    def evaluateCompany(self, company, preferences):
        self.calls += 1
        return {
            "company_score": 80,
            "labor": {"compliant": True, "status": "no_matching_records"},
            "breakdown": {},
            "status": "Scored",
            "warnings": [],
        }


def test_load_or_compute_returns_cached_row_without_recompute():
    profile, listing, criteria = _fixtures()
    fingerprint = evaluation_inputs_fingerprint(profile, criteria, listing)
    stored = N(
        inputs_fingerprint=fingerprint,
        match_score=90,
        resume_score=90,
        company_score=80,
        failed_criteria=[],
        unknown_criteria=[],
        auto_apply_eligible=True,
        explanation="cached",
        labor={"compliant": True},
        company_evaluation={"company_score": 80},
    )
    db = MagicMock()
    db.scalar.return_value = stored
    company_service = CountingCompanyService()

    with patch(
        "app.services.evaluation_cache_service.MatchEvaluationService"
    ) as mock_service:
        result = load_or_compute_evaluation(
            db,
            uuid4(),
            uuid4(),
            profile,
            listing,
            criteria,
            company_service,
        )
        mock_service.assert_not_called()

    assert result["match_score"] == 90
    assert company_service.calls == 0


def test_load_or_compute_recomputes_when_fingerprint_changes():
    profile, listing, criteria = _fixtures()
    stored = N(
        inputs_fingerprint="stale",
        match_score=10,
        resume_score=10,
        company_score=10,
        failed_criteria=[],
        unknown_criteria=[],
        auto_apply_eligible=False,
        explanation="old",
        labor=None,
        company_evaluation=None,
    )
    db = MagicMock()
    db.scalar.return_value = stored
    company_service = CountingCompanyService()

    result = load_or_compute_evaluation(
        db,
        uuid4(),
        uuid4(),
        profile,
        listing,
        criteria,
        company_service,
    )

    assert result["match_score"] == 96
    assert company_service.calls == 1
    db.execute.assert_called()


def test_evaluate_job_includes_labor_without_second_company_call():
    company_service = CountingCompanyService()
    profile, listing, criteria = _fixtures()

    result = MatchEvaluationService(company_service).evaluateJob(
        profile,
        listing,
        criteria,
    )

    assert company_service.calls == 1
    assert result["labor"]["compliant"] is True
    assert result["company_evaluation"]["company_score"] == 80