from app.services.company_evaluation_service import CompanyEvaluationService

def normalized(values):
    return {v.strip().casefold() for v in values or [] if isinstance(v,str) and v.strip()}

class MatchEvaluationService:
    def __init__(self, company_service=None):
        self.company_service=company_service or CompanyEvaluationService()

    def calculateMatchScore(self,user_profile,job_listing):
        skills=normalized(user_profile.skills)
        for item in (user_profile.work_experience or [])+(user_profile.projects or []):
            if isinstance(item,dict): skills |= normalized(item.get('skills'))
        required=normalized(job_listing.required_skills)
        return round(100*len(skills & required)/len(required)) if required else None

    def checkThreshold(self,evaluation_result,criteria):
        score=evaluation_result['match_score']
        if evaluation_result['failed_criteria'] or (score is not None and score<max(75,criteria.minimum_match_score or 75)): return False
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
        if labor is not None:
            compliant=labor.get('compliant') if isinstance(labor,dict) else None
            if compliant is False: failed.append('labor compliance')
            elif compliant is not True: unknown.append('labor compliance')
        evidence={'state':getattr(job_listing.company,'state',None),'salary':job_listing.salary}
        for condition in criteria.mandatory_requirements or []:
            if not isinstance(condition,dict) or 'field' not in condition or 'equals' not in condition: unknown.append(str(condition)); continue
            field=condition['field']
            if evidence.get(field) is None: unknown.append(field)
            elif evidence[field]!=condition['equals']: failed.append(field)
        score=round(.8*resume+.2*cs) if resume is not None and cs is not None else None
        result=dict(match_score=score,resume_score=resume,company_score=cs,failed_criteria=failed,unknown_criteria=unknown)
        result['auto_apply_eligible']=self.checkThreshold(result,criteria)
        result['explanation']=f'Resume: {resume}; company: {cs}; failed: {failed}; unknown: {unknown}. '+('Labor check skipped: no labor provider configured. ' if labor is None else '')+('Manual application only.' if result['auto_apply_eligible'] is False else 'Review required.' if result['auto_apply_eligible'] is None else 'Eligible for review, not submission.')
        return self.generateResults(result)
