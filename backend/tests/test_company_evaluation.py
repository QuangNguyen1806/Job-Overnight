from types import SimpleNamespace as N 
import pytest 
from app.services.company_evaluation_service import CompanyEvaluationService

def test_insufficient_reviews(): 
    assert CompanyEvaluationService().evaluateCompany(N
        (company_id=1, employee_reviews=[]), {'culture':True})['status']=='Insufficient Data'

 