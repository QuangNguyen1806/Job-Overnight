from types import SimpleNamespace as N 
import pytest 
from app.services.company_evaluation_service import CompanyEvaluationService

def test_insufficient_reviews(): 
    assert CompanyEvaluationService().evaluateCompany(N
        (company_id=1, employee_reviews=[]), {'culture':True})['status']=='Insufficient Data'

 

def reviews(**ratings):
    return [{'ratings': ratings}] * 3


def test_empty_preferences_average_every_rated_category():
    result = CompanyEvaluationService().evaluateCompany(
        N(company_id=1, employee_reviews=reviews(culture=5, remote=4)), {})
    assert result['status'] == 'Scored'
    assert result['company_score'] == 90
    assert result['breakdown'] == {'culture': 100, 'remote': 80}


def test_false_preferences_are_ignored():
    result = CompanyEvaluationService().evaluateCompany(
        N(company_id=1, employee_reviews=reviews(culture=5, remote=1)), {'culture': True, 'remote': False})
    assert result['company_score'] == 100
    assert result['breakdown'] == {'culture': 100}


def test_all_false_preferences_score_nothing():
    result = CompanyEvaluationService().evaluateCompany(
        N(company_id=1, employee_reviews=reviews(culture=5, remote=1)), {'remote': False})
    assert result['status'] == 'Insufficient Data'
    assert result['company_score'] is None
    assert result['breakdown'] == {}


def test_missing_category_is_left_out_of_the_score():
    result = CompanyEvaluationService().evaluateCompany(
        N(company_id=1, employee_reviews=reviews(culture=4)), {'culture': True, 'balance': True})
    assert result['status'] == 'Scored'
    assert result['company_score'] == 80
    assert result['breakdown'] == {'culture': 80, 'balance': None}


def test_malformed_reviews_are_skipped():
    bad = ['not a review', None, {'ratings': None}, {'ratings': [5]}, {'text': 'no ratings'}]
    result = CompanyEvaluationService().evaluateCompany(
        N(company_id=1, employee_reviews=bad + reviews(culture=5)), {})
    assert result['status'] == 'Scored'
    assert result['company_score'] == 100



from app.prompts.company_score_prompt import ai_company_scorer, company_score_prompt
from app.prompts.schema import CompanyScoreResponse

ESTIMATE = {'company_score': 78, 'confidence': 'medium',
            'categories': {'culture': 80, 'compensation_benefits': 85, 'work_life_balance': 55,
                           'career_growth': None, 'stability_reputation': 90},
            'summary': 'Listing states pay and benefits.', 'concerns': ['Long hours mentioned']}


def ai_service(answer=ESTIMATE, calls=None, **kwargs):
    def scorer(company, preferences):
        if calls is not None:
            calls.append((company, preferences))
        if isinstance(answer, Exception):
            raise answer
        return CompanyScoreResponse.model_validate(answer)
    return CompanyEvaluationService(ai_scorer=scorer, **kwargs)


def test_no_reviews_uses_the_ai_estimate():
    result = ai_service().evaluateCompany(N(company_id=1, employee_reviews=[]), {})
    assert result['company_score'] == 78
    assert result['score_source'] == 'ai_estimate'
    assert result['status'] == 'Scored (AI estimate)'
    assert result['confidence'] == 'medium'
    # Unscored categories are left out; low ones and the model's concerns become warnings.
    assert result['breakdown'] == {'culture': 80, 'compensation_benefits': 85, 'work_life_balance': 55, 'stability_reputation': 90}
    assert result['warnings'] == ['work_life_balance', 'Long hours mentioned']
    assert result['summary'] == 'Listing states pay and benefits.'


def test_reviews_win_and_the_model_is_not_called():
    calls = []
    reviews = [{'ratings': {'culture': 4}}] * 3
    result = ai_service(calls=calls).evaluateCompany(N(company_id=1, employee_reviews=reviews), {})
    assert (result['company_score'], result['score_source']) == (80, 'reviews')
    assert calls == []


def test_model_saying_too_little_information_stays_insufficient():
    answer = ESTIMATE | {'company_score': None, 'confidence': 'low', 'summary': 'Unknown company.'}
    result = ai_service(answer).evaluateCompany(N(company_id=1, employee_reviews=[]), {})
    assert result['company_score'] is None
    assert result['status'] == 'Insufficient Data'
    assert result['summary'] == 'Unknown company.'


def test_failed_ai_call_is_not_cached_and_is_retried():
    calls = []
    service = ai_service(RuntimeError('OpenRouter down'), calls=calls)
    company = N(company_id=1, employee_reviews=[])
    first = service.evaluateCompany(company, {})
    assert first['company_score'] is None
    assert 'AI company score unavailable' in first['warnings']
    service.evaluateCompany(company, {})
    assert len(calls) == 2


def test_successful_estimate_is_cached():
    calls = []
    service = ai_service(calls=calls)
    company = N(company_id=1, employee_reviews=[])
    service.evaluateCompany(company, {'remote': True})
    service.evaluateCompany(company, {'remote': True})
    assert len(calls) == 1
    assert calls[0][1] == {'remote': True}


def test_labor_record_is_reported_but_does_not_set_the_score():
    labor = {'compliant': False, 'status': 'violations_found', 'violation_cases': [1, 2]}
    result = ai_service(labor_provider=lambda company: labor).evaluateCompany(N(company_id=1, employee_reviews=[]), {})
    assert result['labor'] == labor
    assert result['company_score'] == 78


def test_scorer_sends_company_preferences_and_listing_text(monkeypatch):
    seen = {}

    def fake_generate(prompt, schema):
        seen['prompt'], seen['schema'] = prompt, schema
        return CompanyScoreResponse.model_validate(ESTIMATE)
    monkeypatch.setattr('app.prompts.company_score_prompt.generate_json', fake_generate)
    company = N(name='Trace3', industry='IT services', description=None, state=None,
                listings=[N(description='Interns get mentorship and a $40/hr wage. ' + 'x' * 10_000)])
    ai_company_scorer(company, {'remote': True})
    assert seen['schema'] is CompanyScoreResponse
    assert '"name": "Trace3"' in seen['prompt'] and '"remote": true' in seen['prompt']
    assert '$40/hr' in seen['prompt']
    # Long listings are cut so the prompt stays small.
    assert 'x' * 4001 not in seen['prompt']
