import re

from pydantic import BaseModel

from app.prompts import resume_tailoring_prompt


def _normalize(line):
    return line.strip().lower()


def _skill_pattern(skill):
    return r'(?<!\w)' + re.escape(skill) + r'(?!\w)'


def _required_skills(job_listing):
    skills = job_listing.get('required_skills') if isinstance(job_listing, dict) else getattr(job_listing, 'required_skills', None)
    return [s for s in skills or [] if isinstance(s, str) and s]


class ResumeTailoringService:
    """Builds a job-specific version of a resume without changing its facts.

    The formatter receives (resume_text, job_listing) and returns either the
    tailored resume text or an object/dict with tailored_resume,
    highlighted_skills and highlighted_experience. By default it calls the
    AI prompt in app.prompts.resume_tailoring_prompt.
    """

    def __init__(self, formatter=None):
        self.formatter = formatter

    def highlightResume(self, user_profile, job_listing):
        resume = user_profile.resume_text or ''
        return [s for s in _required_skills(job_listing) if re.search(_skill_pattern(s), resume, re.I)]

    def highlightRelevantExperience(self, user_profile, job_listing):
        skills = self.highlightResume(user_profile, job_listing)
        return [line for line in (user_profile.resume_text or '').splitlines()
                if any(re.search(_skill_pattern(s), line, re.I) for s in skills)]

    def validateOutput(self, originalResume, tailoredResume):
        """Lines may be reordered or dropped, but each must exist in the original."""
        original = {_normalize(s) for s in originalResume.splitlines() if s.strip()}
        tailored = [_normalize(s) for s in tailoredResume.splitlines() if s.strip()]
        return bool(tailored) and all(line in original for line in tailored)

    def _format(self, original, job_listing):
        formatter = self.formatter or resume_tailoring_prompt.tailor_resume_prompt
        output = formatter(original, job_listing)
        if isinstance(output, BaseModel):
            output = output.model_dump()
        if isinstance(output, str):
            return output, [], []
        if isinstance(output, dict):
            return output.get('tailored_resume'), output.get('highlighted_skills') or [], output.get('highlighted_experience') or []
        return None, [], []

    def reformatResume(self, user_profile, job_listing):
        original = user_profile.resume_text or ''
        if not original.strip():
            raise ValueError('Resume is empty or unreadable')
        try:
            tailored, ai_skills, ai_experience = self._format(original, job_listing)
        except Exception as exc:
            raise ValueError('Formatter unavailable; original preserved') from exc
        if not isinstance(tailored, str) or not self.validateOutput(original, tailored):
            raise ValueError('Output adds content not in the original resume')
        tailored = '\n'.join(s.rstrip() for s in tailored.splitlines()).strip()

        # Keep AI highlights only when they are verifiably grounded; otherwise
        # fall back to the deterministic keyword match.
        matched_skills = self.highlightResume(user_profile, job_listing)
        matched_lower = {s.lower() for s in matched_skills}
        skills = [s for s in ai_skills if isinstance(s, str) and s.lower() in matched_lower] or matched_skills

        original_lines = {_normalize(s) for s in original.splitlines() if s.strip()}
        experience = [s.strip() for s in ai_experience if isinstance(s, str) and s.strip() and _normalize(s) in original_lines] \
            or self.highlightRelevantExperience(user_profile, job_listing)

        return dict(tailored_resume=tailored, highlighted_skills=skills,
                    highlighted_experience=experience, status='pending_review')

    def generateTailoredResume(self, user_profile, job_listing):
        return self.reformatResume(user_profile, job_listing)
