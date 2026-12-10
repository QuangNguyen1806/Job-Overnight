import re
from decimal import Decimal, InvalidOperation

from app.services.company_evaluation_service import CompanyEvaluationService

def normalized(values):
    return {v.strip().casefold() for v in values or [] if isinstance(v,str) and v.strip()}

# Checked in order, so "Hybrid (2 days remote)" is hybrid and "full-time contract" is contract.
ARRANGEMENTS=(('hybrid',('hybrid',)),('remote',('remote',)),('onsite',('on-site','onsite','on site','in-office','in office')))
EMPLOYMENT_TYPES=(('internship',('internship','intern','co-op')),('contract',('contract','contractor','temporary')),
                  ('parttime',('part-time','part time')),('fulltime',('full-time','full time')))
ALIASES={'intern':'internship','contractor':'contract','temporary':'contract'}
NEGATIONS={'not','no','non','never'}

def mentions(text,word):
    """True if word appears in text as a whole word and is not negated, as in "not remote" or "non-remote"."""
    for match in re.finditer(r'(?<![a-z])'+re.escape(word)+r'(?![a-z])',text):
        before=re.findall(r'[a-z]+',text[max(0,match.start()-20):match.start()])[-2:]
        if not NEGATIONS & set(before): return True
    return False

def detect(kinds,*texts):
    """The first kind named in the first text that names one; None if none do."""
    for text in texts:
        text=(text or '').casefold()
        for kind,words in kinds:
            if any(mentions(text,w) for w in words): return kind
    return None

def canonical(value):
    value=re.sub(r'[^a-z]','',value.casefold())
    return ALIASES.get(value,value)

def profile_skills(user_profile):
    skills=normalized(user_profile.skills)
    for item in (user_profile.work_experience or [])+(user_profile.projects or []):
        if isinstance(item,dict): skills |= normalized(item.get('skills'))
    return skills

def condition_met(field,actual,expected):
    """True or False; None when the expected value cannot be compared, so the job goes to review."""
    if isinstance(expected,list):
        results=[condition_met(field,actual,e) for e in expected]
        return True if True in results else None if None in results else False
    if field=='salary':
        # A mandatory salary is a floor: a job paying more still passes.
        try: return Decimal(str(actual))>=Decimal(str(expected))
        except (InvalidOperation,ValueError): return None
    if field=='qualifications':
        return actual or not expected
    if isinstance(actual,str) and isinstance(expected,str):
        if field in ('work_arrangement','employment_type'): return canonical(actual)==canonical(expected)
        actual,expected=actual.strip().casefold(),expected.strip().casefold()
        # location and title are free text such as "New York, NY", so a match anywhere in them counts.
        if field in ('location','title'): return expected in actual
    return actual==expected

class MatchEvaluationService:
    def __init__(self, company_service=None):
        self.company_service=company_service or CompanyEvaluationService()

    def calculateMatchScore(self,user_profile,job_listing):
        skills=profile_skills(user_profile)
        required=normalized(job_listing.required_skills)
        return round(100*len(skills & required)/len(required)) if required else None

    def checkThreshold(self,evaluation_result,criteria):
        score=evaluation_result['match_score']
        if evaluation_result['failed_criteria'] or (score is not None and score<max(50, criteria.minimum_match_score or 50)): return False
        if score is None or evaluation_result['unknown_criteria']: return None
        return True

    def generateResults(self,evaluation_result):
        return evaluation_result

    def evaluateJob(self,user_profile,job_listing,criteria):
        resume=self.calculateMatchScore(user_profile,job_listing)
        company=self.company_service.evaluateCompany(job_listing.company,criteria.work_preference or {}) if job_listing.company else {}
        cs=company.get('company_score')
        failed,unknown=[],[]
        if criteria.minimum_salary is not None:
            if job_listing.salary is None: unknown.append('salary')
            elif job_listing.salary<criteria.minimum_salary: failed.append('salary')
        # labor is None only when no labor provider is configured: the check is skipped, not unknown.
        labor=company.get('labor')

        compliant = (
            labor.get('compliant')
            if isinstance(labor, dict)
            else None
        )

        labor_status = (
            labor.get("status")
            if isinstance(labor, dict)
            else None
        )

        if compliant is False:
            failed.append('labor compliance')

        elif compliant is not True and labor_status not in (
            "no_matching_records",
            "no_recent_records",
        ):
            unknown.append('labor compliance')

        location,title,description=(getattr(job_listing,k,None) for k in ('location','title','description'))
        required=normalized(job_listing.required_skills)
        evidence={'state':getattr(job_listing.company,'state',None),'salary':job_listing.salary,'location':location,'title':title,
                  'work_arrangement':detect(ARRANGEMENTS,location,description),
                  'employment_type':detect(EMPLOYMENT_TYPES,title,description),
                  # Whether the profile has every skill the listing requires; unknown if it lists none.
                  'qualifications':required<=profile_skills(user_profile) if required else None}
        for condition in criteria.mandatory_requirements or []:
            if not isinstance(condition,dict) or 'field' not in condition or 'equals' not in condition: unknown.append(str(condition)); continue
            field=condition['field']
            met=None if evidence.get(field) is None else condition_met(field,evidence[field],condition['equals'])
            if met is None: unknown.append(field)
            elif not met: failed.append(field)
        score=round(.8*resume+.2*cs) if resume is not None and cs is not None else None
        result=dict(match_score=score,resume_score=resume,company_score=cs,failed_criteria=failed,unknown_criteria=unknown)
        result['auto_apply_eligible']=self.checkThreshold(result,criteria)
        result['explanation']=f'Resume: {resume}; company: {cs}; failed: {failed}; unknown: {unknown}. '+('Labor check skipped: no labor provider configured. ' if labor is None else '')+('Manual application only.' if result['auto_apply_eligible'] is False else 'Review required.' if result['auto_apply_eligible'] is None else 'Eligible for review, not submission.')
        result['labor'] = labor
        result['company_evaluation'] = company if company else None
        return self.generateResults(result)
