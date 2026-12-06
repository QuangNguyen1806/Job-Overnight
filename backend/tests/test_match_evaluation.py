from types import SimpleNamespace as N 
import pytest 

from app.services.match_evaluation_service import MatchEvaluationService

@pytest.mark.parametrize('score,failed,unknown,expected',[(74,[],[],False),
                                                          (75,[],[],True),
                                                          (90,['salary'],[],False),
                                                          (90,[],['labor'],None)])
def test_threshold(score,failed,unknown,expected):
    assert MatchEvaluationService().checkThreshold(dict(match_score=score,failed_criteria=failed,unknown_criteria=unknown),
                                                   N(minimum_match_score=75)) is expected



class FakeCompanyService:
    def __init__(self, labor):
        self.labor = labor

    def evaluateCompany(self, company, preferences):
        return dict(company_score=100, labor=self.labor)


def perfect_match(labor):
    profile = N(skills=['python'], work_experience=[], projects=[])
    listing = N(required_skills=['python'], salary=None, company=N(state='CA'))
    criteria = N(minimum_match_score=75, minimum_salary=None, work_preference={}, mandatory_requirements=[])
    return MatchEvaluationService(FakeCompanyService(labor)).evaluateJob(profile, listing, criteria)


def test_perfect_match_is_eligible_without_labor_provider():
    result = perfect_match(None)
    assert result['match_score'] == 100
    assert result['auto_apply_eligible'] is True
    assert 'Labor check skipped' in result['explanation']


@pytest.mark.parametrize('labor,expected', [({'compliant': True}, True),
                                            ({'compliant': False}, False),
                                            ({'compliant': None}, None)])
def test_labor_result_decides_eligibility(labor, expected):
    assert perfect_match(labor)['auto_apply_eligible'] is expected
