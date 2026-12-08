from types import SimpleNamespace as N

import pytest

from app.prompts import resume_tailoring_prompt
from app.prompts.schema import TailoredResumeResponse
from app.services.resume_tailoring_service import ResumeTailoringService

RESUME = 'Jane Doe\nSkills: Excel, Python\nBuilt a Python ETL project\nVolunteered at food bank'
JOB = N(required_skills=['Python', 'Go'])


def test_resume_preserved():
    profile = N(resume_text='Python developer')
    job = N(required_skills=['Python'])
    result = ResumeTailoringService(lambda text, _: text).generateTailoredResume(profile, job)
    assert result['highlighted_skills'] == ['Python']
    with pytest.raises(ValueError):
        ResumeTailoringService(lambda *_: 'Invented degree').generateTailoredResume(profile, job)
    assert profile.resume_text == 'Python developer'


def test_reordering_is_allowed():
    tailored = 'Jane Doe\nBuilt a Python ETL project\nSkills: Excel, Python\nVolunteered at food bank'
    result = ResumeTailoringService(lambda *_: tailored).generateTailoredResume(N(resume_text=RESUME), JOB)
    assert result['tailored_resume'] == tailored


def test_dropping_lines_is_allowed():
    tailored = 'Jane Doe\nSkills: Excel, Python\nBuilt a Python ETL project'
    result = ResumeTailoringService(lambda *_: tailored).generateTailoredResume(N(resume_text=RESUME), JOB)
    assert result['tailored_resume'] == tailored


def test_match_ignores_case_and_surrounding_whitespace():
    tailored = '  jane doe  \nBUILT A PYTHON ETL PROJECT'
    assert ResumeTailoringService(lambda *_: tailored).generateTailoredResume(N(resume_text=RESUME), JOB)


def test_reworded_or_empty_output_is_rejected():
    with pytest.raises(ValueError):
        ResumeTailoringService(lambda *_: 'Jane Doe\nBuilt a Go ETL project').generateTailoredResume(N(resume_text=RESUME), JOB)
    with pytest.raises(ValueError):
        ResumeTailoringService(lambda *_: '   \n').generateTailoredResume(N(resume_text=RESUME), JOB)


def test_default_formatter_uses_ai_prompt_and_filters_highlights(monkeypatch):
    calls = []

    def fake_prompt(text, job):
        calls.append((text, job))
        return TailoredResumeResponse(
            tailored_resume='Jane Doe\nBuilt a Python ETL project\nSkills: Excel, Python',
            highlighted_skills=['Python', 'Go'],  # Go is not in the resume
            highlighted_experience=['Built a Python ETL project', 'Led a team of 50'],  # second is invented
        )

    monkeypatch.setattr(resume_tailoring_prompt, 'tailor_resume_prompt', fake_prompt)
    result = ResumeTailoringService().generateTailoredResume(N(resume_text=RESUME), JOB)
    assert calls == [(RESUME, JOB)]
    assert result['tailored_resume'].splitlines()[1] == 'Built a Python ETL project'
    assert result['highlighted_skills'] == ['Python']
    assert result['highlighted_experience'] == ['Built a Python ETL project']
    assert result['status'] == 'pending_review'


def test_ai_failure_is_reported(monkeypatch):
    def boom(*_):
        raise RuntimeError('OPENROUTER_API_KEY is not configured.')

    monkeypatch.setattr(resume_tailoring_prompt, 'tailor_resume_prompt', boom)
    with pytest.raises(ValueError, match='Formatter unavailable'):
        ResumeTailoringService().generateTailoredResume(N(resume_text=RESUME), JOB)


def test_job_listing_serialization_accepts_dict_and_object():
    expected = {'title': 'Dev', 'description': None, 'required_skills': ['Python'], 'location': None}
    assert resume_tailoring_prompt.serialize_job_listing({'title': 'Dev', 'required_skills': ['Python']}) == expected
    assert resume_tailoring_prompt.serialize_job_listing(N(title='Dev', required_skills=['Python'])) == expected


def test_pdf_icon_junk_is_cleaned_and_tidied_lines_pass():
    resume = 'Jane Doe\n\x83 +1 (914) 555-0100 # jane@x.com  ï linkedin.com/in/jane § github.com/jane\nBuilt a Python ETL project'
    tailored = 'Jane Doe\n+1 (914) 555-0100 | jane@x.com | linkedin.com/in/jane | github.com/jane\nBuilt a Python ETL project'
    result = ResumeTailoringService(lambda *_: tailored).generateTailoredResume(N(resume_text=resume), JOB)
    assert result['tailored_resume'] == tailored
    with pytest.raises(ValueError):
        ResumeTailoringService(lambda *_: 'Jane Doe\n+1 (914) 555-0100 | jane@x.com | PhD').generateTailoredResume(N(resume_text=resume), JOB)
