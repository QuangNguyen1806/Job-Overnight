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


def evaluate_with(requirements, skills=('python',), **listing_fields):
    profile = N(skills=list(skills), work_experience=[], projects=[])
    listing = N(**{'required_skills': ['python'], 'salary': None, 'company': N(state='CA'),
                   'location': None, 'description': None, **listing_fields})
    criteria = N(minimum_match_score=75, minimum_salary=None, work_preference={}, mandatory_requirements=requirements)
    return MatchEvaluationService(FakeCompanyService(None)).evaluateJob(profile, listing, criteria)


def test_t_5_2_mandatory_work_arrangement_mismatch_rejects_passing_score():
    result = evaluate_with([{'field': 'work_arrangement', 'equals': 'remote'}], location='New York, NY (On-site)')
    assert result['match_score'] >= 75
    assert result['failed_criteria'] == ['work_arrangement']
    assert result['auto_apply_eligible'] is False


@pytest.mark.parametrize('location,description,expected', [
    ('Remote - US', None, 'remote'),
    ('Hybrid (2 days remote)', None, 'hybrid'),
    ('Austin, TX', 'This is an on-site role.', 'onsite'),
])
def test_matching_work_arrangement_is_eligible(location, description, expected):
    result = evaluate_with([{'field': 'work_arrangement', 'equals': expected}], location=location, description=description)
    assert result['auto_apply_eligible'] is True


def test_unstated_work_arrangement_needs_review():
    result = evaluate_with([{'field': 'work_arrangement', 'equals': 'remote'}], location='Austin, TX')
    assert result['unknown_criteria'] == ['work_arrangement']
    assert result['auto_apply_eligible'] is None


@pytest.mark.parametrize('wanted,eligible', [('new york', True), ('Boston', False)])
def test_mandatory_location_matches_inside_free_text(wanted, eligible):
    result = evaluate_with([{'field': 'location', 'equals': wanted}], location='New York, NY')
    assert result['auto_apply_eligible'] is eligible


@pytest.mark.parametrize('salary,eligible', [(90000, True), (80000, True), (70000, False)])
def test_mandatory_salary_is_a_floor(salary, eligible):
    result = evaluate_with([{'field': 'salary', 'equals': 80000}], salary=salary)
    assert result['auto_apply_eligible'] is eligible


def test_unreadable_mandatory_salary_needs_review():
    result = evaluate_with([{'field': 'salary', 'equals': 'lots'}], salary=90000)
    assert result['unknown_criteria'] == ['salary']
    assert result['auto_apply_eligible'] is None


@pytest.mark.parametrize('description,expected', [
    ('Non-remote position, on-site in Austin.', 'onsite'),
    ('Fully remote, no hybrid days.', 'remote'),
])
def test_negated_arrangements_in_description_are_ignored(description, expected):
    requirement = [{'field': 'work_arrangement', 'equals': 'remote'}]
    result = evaluate_with(requirement, description=description)
    assert result['auto_apply_eligible'] is (expected == 'remote')


def test_not_remote_alone_is_unknown_not_remote():
    result = evaluate_with([{'field': 'work_arrangement', 'equals': 'remote'}], description='This role is not remote.')
    assert result['unknown_criteria'] == ['work_arrangement']


def test_any_of_several_arrangements_can_match():
    result = evaluate_with([{'field': 'work_arrangement', 'equals': ['remote', 'hybrid']}], location='Hybrid - NYC')
    assert result['auto_apply_eligible'] is True


@pytest.mark.parametrize('title,description,wanted,eligible', [
    ('Software Engineer', 'Full-time role with benefits.', 'full-time', True),
    ('Software Engineering Intern', None, 'full time', False),
    ('Backend Developer (Contract)', None, 'contractor', True),
])
def test_mandatory_employment_type(title, description, wanted, eligible):
    result = evaluate_with([{'field': 'employment_type', 'equals': wanted}], title=title, description=description)
    assert result['auto_apply_eligible'] is eligible


def test_mandatory_title_matches_inside_title():
    assert evaluate_with([{'field': 'title', 'equals': 'engineer'}], title='Senior Software Engineer')['auto_apply_eligible'] is True
    assert evaluate_with([{'field': 'title', 'equals': 'designer'}], title='Senior Software Engineer')['failed_criteria'] == ['title']


def test_mandatory_qualifications_need_every_required_skill():
    met = evaluate_with([{'field': 'qualifications', 'equals': True}])
    assert met['auto_apply_eligible'] is True
    # 4 of 5 required skills scores 84, which clears 75, but the mandatory condition still fails.
    missing = evaluate_with([{'field': 'qualifications', 'equals': True}], skills=['python', 'go', 'sql', 'aws'],
                            required_skills=['python', 'go', 'sql', 'aws', 'docker'])
    assert missing['match_score'] >= 75
    assert missing['failed_criteria'] == ['qualifications']
    assert missing['auto_apply_eligible'] is False


def test_unsupported_mandatory_field_still_needs_review():
    result = evaluate_with([{'field': 'visa_sponsorship', 'equals': True}])
    assert result['unknown_criteria'] == ['visa_sponsorship']
    assert result['auto_apply_eligible'] is None
