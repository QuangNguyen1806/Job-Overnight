import re

class ResumeTailoringService:
    def __init__(self,formatter=None): self.formatter=formatter

    def highlightResume(self,user_profile,job_listing):
        return [s for s in job_listing.required_skills or [] if isinstance(s,str) and s and re.search(r'(?<!\w)'+re.escape(s)+r'(?!\w)',user_profile.resume_text or '',re.I)]

    def highlightRelevantExperience(self,user_profile,job_listing):
        skills=self.highlightResume(user_profile,job_listing)
        return [line for line in (user_profile.resume_text or '').splitlines() if any(re.search(r'(?<!\w)'+re.escape(s)+r'(?!\w)',line,re.I) for s in skills)]

    def validateOutput(self,originalResume,tailoredResume):
        return [s.strip() for s in originalResume.splitlines() if s.strip()]==[s.strip() for s in tailoredResume.splitlines() if s.strip()]

    def reformatResume(self,user_profile,job_listing):
        original=user_profile.resume_text or ''
        if not original.strip(): raise ValueError('Resume is empty or unreadable')
        try: output=self.formatter(original,job_listing) if self.formatter else '\n'.join(s.rstrip() for s in original.splitlines()).strip()
        except Exception as exc: raise ValueError('Formatter unavailable; original preserved') from exc
        if not isinstance(output,str) or not self.validateOutput(original,output): raise ValueError('Output changes original facts or line order')
        return dict(tailored_resume=output,highlighted_skills=self.highlightResume(user_profile,job_listing),highlighted_experience=self.highlightRelevantExperience(user_profile,job_listing),status='pending_review')

    def generateTailoredResume(self,user_profile,job_listing): return self.reformatResume(user_profile,job_listing)
