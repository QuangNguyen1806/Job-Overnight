from app.services.resume_tailoring_service import ResumeTailoringService
import pytest 
from types import SimpleNamespace as N

def test_resume_preserved():
    profile=N(resume_text='Python developer')
    job=N(required_skills=['Python'])
    assert ResumeTailoringService().generateTailoredResume(profile,job)['highlighted_skills']==['Python']
    with pytest.raises(ValueError): ResumeTailoringService(lambda *_:'Invented degree').generateTailoredResume(profile,job)
    assert profile.resume_text=='Python developer'