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
