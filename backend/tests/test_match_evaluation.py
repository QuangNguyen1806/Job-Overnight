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

